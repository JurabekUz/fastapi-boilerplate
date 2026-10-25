# AGENTS.md

Bu loyihada ishlaydigan har bir kishi va har bir AI agent uchun yagona qoidalar manbai.
Qoida bu yerda yozilmagan bo'lsa — mavjud kodga qarang (`modules/users` — namuna modul).
Qoidalarning ko'pi CI'da avtomatik tekshiriladi; "tekshiriladi" belgisi shuni bildiradi.

**Stack:** Python 3.12 · FastAPI · Tortoise ORM 1.x (built-in migratsiyalar) · PostgreSQL · Pydantic v2 · fastadmin · uv · ruff · pyrefly · import-linter · pytest

## Buyruqlar

```bash
make db                       # lokal Postgres (docker, port 5436)
make run                      # uvicorn --reload → /docs, /admin
make check                    # ruff + pyrefly + import-linter + pytest — commit'dan oldin SHART
make test                     # faqat pytest;  uv run pytest tests/users -k login
make module name=products     # yangi modul skeleti (7 fayl + migrations + test)
make makemigrations           # model o'zgarganda
make migrate
make superuser email=a@b.uz
```

Ish "tugadi" degani — `make check` yashil. Faqat testlar o'tishi yetarli emas.

---

## 1. Arxitektura

### 1.1 Qatlamlar (tekshiriladi: import-linter)

```
main.py  →  admin/  →  modules/  →  shared/  →  core/
```

Chapdagi o'ngdagini import qila oladi, **aksi hech qachon**.

| Papka | Nima | Misol |
|---|---|---|
| `core/` | Ilova busiz ishlamaydigan infratuzilma. Hech narsani import qilmaydi. | config, database, exceptions, security, context, request_meta, logging |
| `shared/` | Biznesga bog'liq bo'lmagan, istalgan loyihada qayta ishlatiladigan qismlar | auth, rbac, audit, notifications, files, pagination, filters |
| `modules/` | Loyihaning biznes mantig'i | users, products, orders |
| `admin/` | fastadmin GUI resurslari | |
| `main.py` | Composition root — hamma narsa faqat shu yerda ulanadi | |

Savol "bu `shared`ga tegishlimi?" — javob: boshqa loyihaga o'zgarishsiz ko'chirsa bo'ladimi? Ha bo'lsa `shared`.

`shared` `modules`ni bilmasligi kerak bo'lgan joyda (masalan, foydalanuvchini yuklash) —
**inversiya**: `shared` funksiya turini e'lon qiladi, `main.py` uni ulaydi
(`configure_context_loader(...)`). `if/import` bilan aylanib o'tish taqiqlangan.

### 1.2 Ro'yxatga olish — `core/registry.py`

Yangi app nomi faqat `SHARED_APPS` yoki `DOMAIN_APPS`ga yoziladi. Shundan avtomatik:
`TORTOISE_ORM` (models + `migrations/<app>/`), `router.py`dagi `router`, `permissions.py`dagi `PERMISSIONS`.
`main.py`ga qo'lda router qo'shilmaydi.

### 1.3 Modul anatomiyasi (tekshiriladi: `tests/test_architecture.py`)

```
modules/<name>/
├── models.py        ORM modellari. Mantiq yo'q.
├── enums.py         (ixtiyoriy) StrEnum'lar — schemas ham, models ham import qiladi
├── permissions.py   PermissionEnum + PERMISSIONS
├── schemas.py       Pydantic: request/response/filters
├── repository.py    Faqat DB so'rovlari
├── services.py      Biznes mantiq
├── dependencies.py  Depends() fabrikalari
└── router.py        Yupqa HTTP qatlam
```

| Fayl | Qabul qiladi / qaytaradi | Import qila **olmaydi** (o'z app'idan) |
|---|---|---|
| `models.py` | — | schemas, repository, services, router, dependencies |
| `enums.py`, `permissions.py` | — | app'ning boshqa hech bir fayli |
| `schemas.py` | — | models, repository, services |
| `repository.py` | Oddiy turlar, `dict`, model instansiyasi → model / `None` / `(list, total)` | schemas, services, router |
| `services.py` | `ctx`, Pydantic sxema, oddiy turlar → model yoki Read sxema | router, dependencies, **fastapi** |
| `router.py` | HTTP → bitta servis chaqiruvi | repository, models |

**Modullar orasida** faqat `services`, `schemas`, `dependencies`, `permissions`, `enums` orqali.
Boshqa modulning `models` yoki `repository`sini import qilish taqiqlangan — kerakli ma'lumotni
o'sha modulning servisi beradi (`await self.products.ensure_exists(ctx, product_id)`).
FK uchun model import kerak emas: `fields.ForeignKeyField("products.Product")`.

`BaseRepository` / `BaseService` yo'q. Umumiy narsa — kompozitsiya:
`shared/filters.py` (`apply_search`, `apply_date_range`, `apply_ordering`, `alive`), `shared/pagination.py` (`paginate`, `Page`).

---

## 2. RequestContext va RequestMeta

### 2.1 `RequestContext` (`core/context.py`) — "kim va nima qila oladi"

```python
@dataclass(frozen=True, slots=True)
class RequestContext:
    user_id: int | None            # None — tizim yoki anonim
    permissions: frozenset[str]
    is_superuser: bool
    is_system: bool

    def has(perm) / has_all(codes) / require(*perms) / require_user_id()
    @classmethod system() / for_user(user_id)
```

- So'rov boshida **bir marta** yaratiladi: `shared/auth/dependencies.py::get_ctx`
  (token → `UserService.build_context` → user + rollardagi ruxsatlar). Servislar ruxsat yoki
  foydalanuvchini qayta so'ramaydi.
- Servisga **birinchi argument** sifatida aniq uzatiladi. Hech qachon contextvars'ga qo'yilmaydi —
  servis kim nomidan ishlayotgani signaturada ko'rinishi kerak.
- Servis HTTP'ni bilmaydi: router, background task, skript, test — hammasi bir xil chaqiradi.
  Task va skriptlarda: `RequestContext.system()` (audit'da `actor_type=system`).
- Faqat avtorizatsiya qaroriga ta'sir qiladigan maydonlar. request_id/ip/user_agent — bu yerda emas.
- Multi-tenant loyihada shu klassga `org_id`, `membership_id`, `store_ids` qo'shiladi va
  `require_store()` kabi tekshiruvlar ham shu klassda yoziladi — qoidalar bitta joyda.

### 2.2 `RequestMeta` (`core/request_meta.py`) — log va audit uchun

`RequestMetaMiddleware` har so'rovda contextvar'ga yozadi: `request_id`, `ip`, `user_agent`.
`current_meta()`ni **faqat infratuzilma** o'qiydi: logging, `shared/audit`, xatolik javoblari.
**Servis va repository `current_meta()`ni o'qimaydi.** Background task'da `None` — kod bunga tayyor;
kerak bo'lsa `with bind_meta(RequestMeta.new()): ...`.

### 2.3 Router va servisda ruxsat tekshiruvi

```python
# router.py — tez rad etish va OpenAPI uchun
@router.post("", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
async def create_product(
    data: ProductCreate,
    ctx: Annotated[RequestContext, Depends(require(ProductPermission.CREATE))],
    service: ProductServiceDep,
):
    return await service.create(ctx, data)


# services.py — servis router'siz ham chaqiriladi, shuning uchun o'zi ham tekshiradi
async def create(self, ctx: RequestContext, data: ProductCreate) -> Product:
    ctx.require(ProductPermission.CREATE)
    ...
```

Har bir public servis metodi (o'qish ham) `ctx` oladi va `ctx.require(...)` bilan boshlanadi.
Istisnolar: `register`, `login`, `refresh` (aktyor hali yo'q) va `/users/me` amallari
(foydalanuvchi o'zi bilan ishlaydi — `ctx.require_user_id()`).

---

## 3. RBAC — ruxsatlar kodda, rollar DB'da

- **Ruxsat** — kod tekshiradigan narsa, shuning uchun kodda: har bir app `permissions.py`da
  ```python
  class ProductPermission(PermissionEnum):
      READ = "products.read", "Mahsulotlarni ko'rish"  # qiymat "<app>.<action>", label — UI uchun


  PERMISSIONS = ProductPermission
  ```
  Kod faqat enum a'zosini ishlatadi (`ctx.require(ProductPermission.READ)`) — satr literal emas.
  Prefiks va takrorlanish `catalog.register` da tekshiriladi.
- **Rol** — ruxsatlar to'plami, DB'da (`roles`, `role_permissions`, `user_roles`); admin
  `/api/v1/roles` orqali boshqaradi. Noma'lum ruxsat kodi saqlanmaydi.
- **Superuser** (`is_superuser`) — barcha tekshiruvdan o'tadi; API orqali o'rnatilmaydi
  (faqat `make superuser` yoki admin panel). Admin panelga faqat superuser kiradi.
- **Privilege escalation**: aktyor faqat o'zida bor ruxsatlarni bera oladi (rolga yoki rolni
  foydalanuvchiga), va faqat o'zidan kuchsiz foydalanuvchi/rolni boshqara oladi (`ctx.has_all(...)`).
  O'z rollarini o'zgartirish va o'zini faolsizlantirish taqiqlangan.

---

## 4. API konsepsiyasi

### 4.1 URL va metodlar

- Hammasi `/api/v1` ostida. Buzuvchi o'zgarish — yangi versiya (`/api/v2`), eski versiya bir muddat yashaydi.
- Resurs nomi — **ko'plikda, kebab-case**: `/users`, `/audit-logs`, `/order-items`.
- Ichma-ich faqat bitta daraja va faqat haqiqiy egalik bo'lsa: `/orders/{id}/items`.
- Foydalanuvchining o'zi: `/users/me` (`/users/{id}`dan oldin ulanadi).

| Amal | So'rov | Javob |
|---|---|---|
| Ro'yxat | `GET /products?q=&page=&size=&ordering=-created_at&<filters>` | `200 Page[ProductRead]` |
| Dropdown | `GET /products/options?q=` | `200 list[SelectOption]` — `{id, name}`, max 50 |
| Bitta | `GET /products/{id}` | `200 ProductRead` |
| Yaratish | `POST /products` | `201 ProductRead` (murakkab agregat — `201 ActionResponse`) |
| Qisman tahrir | `PATCH /products/{id}` | `200 ProductRead` — faqat yuborilgan maydonlar (`exclude_unset`) |
| To'plamni almashtirish | `PUT /users/{id}/roles` | `200` — butun to'plam yuboriladi |
| O'chirish | `DELETE /products/{id}` | `204` bo'sh |
| CRUD'ga sig'maydigan amal | `POST /orders/{id}/cancel`, `POST /users/{id}/set-password` | `200 ActionResponse` yoki yangilangan Read |

`PUT` faqat butun resurs/to'plamni almashtirishda. Oddiy tahrir — doim `PATCH`.

**Yozish javobi:** oddiy entity — `Read` sxema (frontend qayta so'ramaydi). Ko'p relationli
agregat — `ActionResponse(id=...)`; frontend keshni invalidatsiya qilib qayta oladi.

### 4.2 Ro'yxatlar: pagination, qidiruv, filter, saralash

- Pagination — raqamli: `page` (1 dan), `size` (1–100, standart 20). Javob: `{items, total, page, size, pages}`.
- `q` — asosiy matn maydonlari bo'yicha `icontains` (`apply_search`).
- Filtrlar — modulning `<Entity>Filters` Pydantic sxemasi, router'da `Annotated[XFilters, Query()]`.
  FK'lar `<name>_id`, sana oralig'i `from_date`/`to_date` (to_date kun oxirigacha kiradi).
- `ordering=-created_at` — faqat repository'dagi `ORDERING_FIELDS` oq ro'yxatidan; boshqasi `400 INVALID_ORDERING`.
- Har bir ro'yxat so'rovida relationlar `prefetch_related` bilan oldindan yuklanadi (N+1 yo'q).

### 4.3 Ma'lumot formati

- JSON maydonlari `snake_case`. Sana/vaqt — ISO 8601, UTC (`2026-01-31T10:00:00Z`). Sana — `2026-01-31`.
- Pul va miqdor — `Decimal`, JSON'da satr: `Money`, `Quantity` (`shared/types.py`). Hech qachon `float`.
- ID — `int`. Bog'liq obyekt Read'da — qisqa sxema (`RoleBrief {id, name}`), to'liq obyekt emas.
- Maxfiy maydonlar (`hashed_password`, tokenlar) hech qaysi Read sxemada bo'lmaydi.
- Fayl — DB'da media'ga nisbatan yo'l, javobda URL (`shared/files`).

### 4.4 Xatoliklar

Har qanday xatolik bir xil shaklda:

```json
{"success": false, "code": "EMAIL_TAKEN", "message": "Bu email bilan hisob allaqachon mavjud",
 "details": [{"field": "email", "message": "..."}], "request_id": "f26..."}
```

| Status | Exception (`core/exceptions.py`) | Qachon |
|---|---|---|
| 400 | `DomainException` | Biznes qoidasi buzildi |
| 401 | `UnauthorizedException` | Token yo'q/yaroqsiz |
| 403 | `PermissionDeniedException` | Ruxsat yo'q, privilege escalation |
| 404 | `NotFoundException` | Resurs yo'q |
| 409 | `ConflictException` | Unikallik, holat ziddiyati |
| 422 | (Pydantic) | Validatsiya |
| 500 | — | Kutilmagan; mijozga umumiy xabar, logga traceback |

- `code` — barqaror, `UPPER_SNAKE`, entity bilan: `USER_NOT_FOUND`, `ROLE_NAME_TAKEN`. Frontend tarjima va mantiqni shunga quradi — **`code`ni o'zgartirish buzuvchi o'zgarish**.
- `message` — o'zbekcha, foydalanuvchiga ko'rsatsa bo'ladigan matn. DB/ichki xato matni hech qachon chiqmaydi.
- Yangi tur kerak bo'lsa — subklass, handler'ga tegilmaydi:
  ```python
  class InsufficientStockException(ConflictException):
      code = "INSUFFICIENT_STOCK"
  ```

### 4.5 Auth

`POST /auth/login` → `{access_token, refresh_token}` (access 30 daqiqa, refresh 14 kun);
`POST /auth/refresh`; so'rovlarda `Authorization: Bearer <access>`. Token'da faqat `sub`
(user id) va `type` — rol/ruxsat token'ga yozilmaydi (o'zgarsa darhol kuchga kirishi uchun).
`GET /users/me` foydalanuvchi va uning `permissions` ro'yxatini qaytaradi — frontend UI'ni shunga qarab ko'rsatadi.

### 4.6 Tizim endpointlari

`/health` — jarayon tirik; `/ready` — DB'ga ulanish bor. `/docs` production'da o'chiq.
Har javobda `X-Request-ID` sarlavhasi; mijoz o'zinikini yuborsa, o'shani ishlatamiz.

---

## 5. Ma'lumotlar bazasi

- Har bir model: `TimestampMixin`, `class Meta: table = "snake_case_plural"`, `__str__`.
- `get_or_none()` — servis `None`ni `NotFoundException`ga aylantiradi. Bare `.get()` yo'q.
- Ko'p bosqichli yozish — servisda `async with in_transaction():`. Audit yozuvi ham tranzaksiya
  ichida: amal bekor bo'lsa, audit ham yozilmaydi; audit yozilmasa, amal ham bekor.
- Repository `save(update_fields=[...])` bilan faqat o'zgargan ustunlarni yozadi.
- Soft delete kerak bo'lsa: `SoftDeleteMixin` + repository'da `alive(query)`. Foydalanuvchilar uchun — `is_active`.

### Migratsiyalar

1. `models.py`ni o'zgartiring.
2. `make makemigrations` → `migrations/<app>/000N_*.py`ni **o'qib chiqing**: faqat kutilgan o'zgarishlar bormi.
   App'lar orasidagi M2M uchun `dependencies = [("<app>", "000N_...")]`ni Tortoise o'zi qo'shmaydi — tekshiring.
3. `make migrate`. Model va migratsiya — bitta commit'da.
4. DB'ni qo'lda `ALTER` qilish, qo'llangan migratsiyani tahrirlash taqiqlangan — yangi migratsiya yozing.

---

## 6. Audit log

Har bir **yozish** amali (create/update/delete, parol, rol, login) `shared/audit`ga yoziladi:

```python
before = _snapshot(user)
async with in_transaction():
    user = await self.repo.update(user, changes)
    await self.audit.record(ctx, AuditAction.UPDATE, "user", user.id, changes=diff(before, _snapshot(user)))
```

`diff()` faqat o'zgargan maydonlarni oladi va maxfiy kalitlarni yashiradi. Aktyor `ctx`dan,
request_id/ip/user_agent `current_meta()`dan avtomatik. O'qish `audit.read` ruxsati bilan: `GET /audit-logs`.

---

## 7. Python uslubi

Maqsad — o'qilishi oson, aniq turlangan, ortiqcha abstraksiyasiz kod. Til imkoniyatini
"chiroyli" bo'lgani uchun emas, **muammoni aniqroq ifodalagani uchun** ishlatamiz.

| Vosita | Qachon | Misol |
|---|---|---|
| `@dataclass(frozen=True, slots=True)` | Ichki qiymat obyektlari — validatsiya kerak emas | `RequestContext`, `RequestMeta`, `StoredFile` |
| Pydantic `BaseModel` | Faqat chegarada: HTTP request/response, tashqi API | `UserCreate`, `UserRead` |
| `StrEnum` / `PermissionEnum` | Cheklangan qiymatlar to'plami — satr literal o'rniga | `AuditAction`, `UserPermission` |
| PEP 695 generiklar, `type` alias | Generik funksiya/klass | `class Page[T]`, `def paginate[M: Model](...)`, `type ContextLoader = ...` |
| `Protocol` | Qatlamni konkret implementatsiyadan ajratish | `Upload`, `NotificationChannel` |
| `Annotated[..., Depends()]` + alias | FastAPI DI | `UserServiceDep`, `CurrentContext` |
| `Annotated` tip + validator | Qayta ishlatiladigan maydon qoidasi | `Email = Annotated[EmailStr, AfterValidator(str.lower)]` |
| Keyword-only (`*`) | 2 tadan ortiq parametr yoki bool flag | `get_page(self, *, q, limit, offset)` |
| `match` | Strukturaga qarab tarmoqlanish (`if/elif` zanjiri o'rniga) | `audit._actor_type` |
| Walrus `:=` | Qiymatni olish + tekshirish bir joyda | `if unknown := catalog.unknown(codes):` |
| `Self`, `@classmethod` konstruktor | Nomlangan yaratish usullari | `RequestContext.system()`, `Page.build()` |
| `contextmanager` + `ContextVar` | Faqat infratuzilma konteksti | `bind_meta()` |
| `asyncio.TaskGroup` | Mustaqil tashqi IO'ni parallel qilish | Bir nechta HTTP API chaqiruvi. **DB tranzaksiya ichida emas** |
| `frozenset` | O'zgarmas to'plam, `<=` bilan subset | `ctx.permissions` |

**Qoidalar:**
- Har bir funksiya argument va qaytish turiga ega. `Any` faqat haqiqatan dinamik joyda (`dict[str, Any]` — repository payload). PEP 604: `X | None`, `list[X]` (ruff `UP`).
- Guard clause — ichma-ich `if` o'rniga erta `return`/`raise`.
- Funksiya bitta ishni qiladi; servis metodi ~30 qatordan oshsa — ichki `_helper`ga ajrating.
- Sehrli satr/son yo'q — modul darajasidagi konstanta yoki enum (`AUDIT_ENTITY = "user"`).
- Mutable default argument, bare `except`, `print`, `assert` (testdan tashqari) — taqiqlangan (ruff).
- Datetime doim timezone bilan (`datetime.now(UTC)`) — ruff `DTZ`.
- Bloklovchi IO async funksiyada yo'q (ruff `ASYNC`); fayl — `anyio`, HTTP — `httpx.AsyncClient`.
- Izoh "nima"ni emas, "nega"ni tushuntiradi. Kod o'zi tushunarli bo'lsa — izoh yozilmaydi.
- Meros faqat framework talab qilganda (`Model`, `BaseModel`, `Exception`) va mixin'lar uchun.

**Til:** identifikatorlar, tip nomlari, jadval nomlari, enum qiymatlari, commit xabarlari — inglizcha.
Foydalanuvchiga ko'rinadigan matnlar (`message`, ruxsat `label`), docstring va izohlar — o'zbekcha.

---

## 8. Testlar

- Haqiqiy PostgreSQL (`TEST_DATABASE_URL`) — sqlite emas. Har testdan keyin jadvallar TRUNCATE.
- `tests/factories.py`: `make_user(permissions=[...], is_superuser=...)`, `make_role(...)`,
  `make_ctx(*perms)`, `auth_headers(user)`.
- Servis — HTTP'siz, `make_ctx(...)` bilan; endpoint — `client` bilan.
- Har bir yangi endpoint uchun kamida: muvaffaqiyatli holat, ruxsatsiz (403) va
  autentifikatsiyasiz (401) holat, asosiy biznes qoidasi buzilishi (`code` tekshiriladi).
- Test nomi — xatti-harakat: `test_cannot_grant_role_with_permissions_you_lack`.

---

## 9. AI agent uchun ish tartibi

1. Vazifani boshlashdan oldin tegishli modulni va shu faylni o'qing. Namuna — `modules/users`.
2. Yangi modul — faqat `make module name=<plural>`; keyin skeletni moslang.
3. Model o'zgarsa — §5 migratsiya tartibi; migratsiya faylini o'qib tekshiring.
4. Yangi endpoint — §4 jadvaliga mos URL/metod/javob; ruxsat `permissions.py`da; servis `ctx.require`.
5. Yozish amali — tranzaksiya + audit.
6. Testlar (§8) — keyin `make check`. Yashil bo'lmaguncha ish tugamagan.
7. Qoidaga zid ish talab qilinsa — qoidani jimgina buzmang, foydalanuvchiga ayting.
   Qoida o'zgarsa — avval shu faylni yangilang.

## 10. Taqiqlar (qisqa ro'yxat)

- Router'da ORM so'rovi yoki biznes mantiq.
- Servisda `HTTPException`, `Request`, `fastapi` importi.
- Repository'ga Pydantic sxema uzatish.
- Boshqa modulning `models`/`repository`sini import qilish.
- `RequestContext`ni contextvars'ga qo'yish yoki servisda `current_meta()` o'qish.
- Ruxsatni satr literal bilan tekshirish (`"users.read"`) — faqat `PermissionEnum`.
- Rol nomiga qarab mantiq (`if role.name == "Admin"`) — faqat ruxsatlar.
- `float` bilan pul hisoblash.
- `.env`, sirlar yoki `storage/` tarkibini commit qilish.
- `make check`siz "tayyor" deyish.
