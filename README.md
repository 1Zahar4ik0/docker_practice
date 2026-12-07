Основа — учебный калькулятор на Python и Flask. `POST /calculate` выполняет операцию и сохраняет запись в Redis, `GET /calculations/<id>` читает её. Для контейнеризации добавлены Dockerfile, .dockerignore и compose.yaml; адрес Redis передаётся через REDIS_URL.

Из корня проекта:

```powershell
docker compose up -d --build --wait
docker compose ps
```

Первая команда собирает образ и запускает приложение и Redis в фоне, ожидая запуска сервисов. Вторая показывает их состояние.

Приложение доступно на http://localhost:8080. Redis доступен только внутри сети Compose по адресу `redis:6379`. Проверка `redis-cli ping` позволяет дождаться готовности Redis перед запуском приложения.

В `.env.example` приведено учебное значение `REDIS_URL=redis://redis:6379/0`

```powershell
$url = "http://localhost:8080"
$body = '{"a":20,"b":4,"operation":"/"}'
$r = irm "$url/calculate" -Method Post -ContentType application/json -Body $body
$r
irm "$url/calculations/$($r.id)"
```

`irm` — сокращение Invoke-RestMethod. POST создаёт вычисление, GET читает его по ID. Используются операции `+`, `-`, `*`, `/`. Переменные сохраняются в текущем окне PowerShell.


Стадия `build` устанавливает зависимости из requirements.txt в `/install`. Стадия `runtime` получает зависимости через `COPY --from=build /install /usr/local` и файл app.py. Команда запуска — `python app.py`. Windows-окружение venv в образ не переносится.

.dockerignore исключает локальные каталоги из контекста сборки. Файлы .git, venv и т.д., т.п.


```powershell
docker compose --progress=plain build app
```

После первой сборки в app.py изменён текст `Calculation not found` на `No calculation with this ID`. Затем выполнена та же команда сборки.

Ключевые строки фактического вывода:

```text
#10 [build 4/4] RUN pip install --no-cache-dir --prefix=/install -r requirements.txt
#10 CACHED
#13 [runtime 5/5] COPY app.py .
#13 DONE 0.0s
```

Зависимости остались в кэше, а изменённый исходник скопирован заново: requirements.txt копируется и обрабатывается до app.py


После создания записи командами выше:

```powershell
docker volume ls
docker compose down
docker compose up -d --wait
irm "$url/calculations/$($r.id)"
```

`down` удаляет контейнеры и сеть проекта. Повторный `up` создаёт контейнеры, а GET читает ранее созданную запись. В выполненном опыте вычисление `20 / 4` осталось доступно. Ключевое поле ответа после пересоздания:

```text
result : 5,0
```

Данные сохраняет именованный том `docker_partice_redis-data`, подключённый к `/data` Redis. В Redis включён AOF: `--appendonly yes`.


```powershell
docker compose stop redis
irm "$url/calculations/$($r.id)"
docker compose logs --tail=20 app
```

Первая команда останавливает только Redis. Запрос к данным возвращает HTTP 503. В фактическом ответе:

```json
{"error":"Redis unavailable"}
```

Ключевые строки диагностики:

```text
redis.exceptions.ConnectionError: Error -5 connecting to redis:6379. No address associated with hostname.
"GET /calculations/7a88931280524a1f8943674eb0a0576e HTTP/1.1" 503 -
```

Восстановление:

```powershell
docker compose up -d --wait redis
irm "$url/calculations/$($r.id)"
```

Redis снова запускается; повторный GET возвращает сохранённое вычисление. Фактический результат:

```text
a         : 20,0
b         : 4,0
id        : 7a88931280524a1f8943674eb0a0576e
operation : /
result    : 5,0
```

Перезапуск приложения не потребовался.


Выполнено из исходного проекта `D:\docker_partice`. Каталог копии и имя Compose для повторного опыта должны быть новыми

```powershell
docker compose down
git clone D:\docker_partice D:\docker_partice_check
cd D:\docker_partice_check
docker compose -p calculator-clean up -d --build --wait
docker compose -p calculator-clean ps
```

`down` освобождает порт 8080. `git clone` создаёт чистую копию, новое имя Compose создаёт отдельную сеть и свежий том `calculator-clean_redis-data`.

Фактически запущены `calculator-clean-app-1` и `calculator-clean-redis-1`; Redis имеет состояние `healthy`.

Создание и чтение записи в чистом окружении:

```powershell
$url = "http://localhost:8080"
$body = '{"a":7,"b":3,"operation":"*"}'
$r = irm "$url/calculate" -Method Post -ContentType application/json -Body $body
irm "$url/calculations/$($r.id)"
```

Ключевые строки фактического лога:

```text
"POST /calculate HTTP/1.1" 201 -
"GET /calculations/d76baff87cdb4be6b4a2b45cc1ac85d6 HTTP/1.1" 200 -
```