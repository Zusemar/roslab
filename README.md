# OpenClaw ROS 2 Demo Robot

Демонстрационный стенд для курсовой работы: OpenClaw управляет самостоятельно разработанным
эмулятором мобильного робота через ROS 2.

## Как проект связан с OpenClaw

```text
Сообщение пользователя в Telegram
        |
        v
OpenClaw Gateway
        |
        +-- загружает skill control-demo-robot
        |   Skill объясняет агенту допустимые команды и ROS 2-сервисы
        |
        +-- загружает plugin ROSClaw
            Plugin добавляет tools ros2_service_call и ros2_subscribe_once
        |
        v
ROSClaw -> WebSocket ws://localhost:9090 -> rosbridge
        |
        v
ROS 2-сервисы /move_distance, /rotate_angle, /stop, /reset_pose
        |
        v
Самостоятельно разработанный эмулятор робота
```

OpenClaw отвечает за получение сообщения, понимание естественного языка и выбор инструмента.
Skill не двигает робота самостоятельно: он сообщает агенту правила управления. ROSClaw
выполняет выбранный вызов ROS 2 через rosbridge.

## Что входит в MVP

- ROS 2 Jazzy-эмулятор дифференциального робота;
- команды движения на расстояние, поворота на угол, остановки и сброса;
- стандартные топики `/cmd_vel`, `/odom`, `/tf`, `/joint_states`, `/battery_state`;
- браузерная визуализация траектории;
- OpenClaw-скилл с ограниченным интерфейсом `robotctl`;
- опциональное подключение стороннего ROSClaw через rosbridge.

Границы собственной и сторонней разработки описаны в [COURSEWORK_SCOPE.md](COURSEWORK_SCOPE.md).
Краткий обзор интеграционного проекта находится в [ROSCLAW_OVERVIEW.md](ROSCLAW_OVERVIEW.md).
Подробный воспроизводимый запуск и команды доказательства работы ROS 2 находятся в
[RUNBOOK.md](RUNBOOK.md). Материал для будущего оформления пояснительной записки находится в
[COURSEWORK_NOTES.md](COURSEWORK_NOTES.md).

## Первоначальная настройка

Все команды выполняются из каталога проекта:

```bash
cd /Users/alex/Documents/openclawSKILL
chmod +x scripts/*.sh skills/control-demo-robot/scripts/robotctl.sh
```

### 1. Запустить ROS 2 и робота

```bash
./scripts/demo.sh
```

Команда собирает и запускает Docker-контейнер:

- визуализатор: `http://localhost:8080`;
- rosbridge для ROSClaw: `ws://localhost:9090`.

### 2. Установить skill в OpenClaw

```bash
./scripts/install_skill.sh
```

Установщик помещает локальный skill в `~/.openclaw/workspace/skills/control-demo-robot`.

Проверка:

```bash
openclaw skills info control-demo-robot
```

### 3. Установить и настроить ROSClaw

```bash
./scripts/install_rosclaw.sh
```

Скрипт устанавливает сторонний plugin, разрешает его загрузку и настраивает подключение к
`ws://localhost:9090`.

Проверка:

```bash
openclaw plugins doctor
```

Допустимо предупреждение о legacy `before_agent_start`. Ошибок загрузки быть не должно.

### 4. Настроить модель OpenClaw

OpenClaw нужен доступ к LLM, чтобы понимать сообщения пользователя и выбирать ROS tools.

```bash
openclaw models auth add
openclaw models status
```

В интерактивном меню выберите доступного провайдера и модель. Этот шаг выполняется один раз.

### 5. Настроить Telegram

1. Откройте `@BotFather` в Telegram.
2. Выполните `/newbot`.
3. Получите токен созданного бота.
4. Выполните:

```bash
TELEGRAM_BOT_TOKEN="<token>" ./scripts/configure_telegram.sh
```

Проверка:

```bash
openclaw channels status --probe
```

Не сохраняйте Telegram-токен в файлах проекта или Git.

## Обычный запуск всей системы

После первоначальной настройки достаточно двух терминалов.

Терминал 1, робот и визуализация:

```bash
cd /Users/alex/Documents/openclawSKILL
./scripts/demo.sh
```

Терминал 2, OpenClaw и Telegram:

```bash
openclaw gateway run
```

В логе Gateway должны появиться строки:

```text
RosClaw plugin loaded successfully
ROS2 transport connected (mode: rosbridge)
```

После этого откройте `http://localhost:8080` и отправляйте боту:

- `проедь вперёд 1 метр`;
- `поверни направо на 90 градусов`;
- `проедь назад полметра`;
- `где находится робот?`;
- `остановись`;
- `сбрось позицию`.

## Проверка без Telegram

Проверить OpenClaw-агента через терминал при запущенном Gateway:

```bash
openclaw agent --agent main --message "Проедь вперёд на 1 метр и сообщи координаты"
```

Проверить непосредственно ROS 2-управление, без OpenClaw:

```bash
skills/control-demo-robot/scripts/robotctl.sh status
skills/control-demo-robot/scripts/robotctl.sh move 1
skills/control-demo-robot/scripts/robotctl.sh turn -90
skills/control-demo-robot/scripts/robotctl.sh stop
skills/control-demo-robot/scripts/robotctl.sh reset
```

## Остановка

Остановить OpenClaw Gateway, запущенный в терминале: `Ctrl+C`.

Остановить робота:

```bash
docker compose down
```

## Диагностика

```bash
docker compose ps
docker compose logs --tail=100
openclaw skills info control-demo-robot
openclaw plugins doctor
openclaw channels status --probe
openclaw logs --follow
```

Если визуализатор показывает `ROS 2 подключён`, rosbridge и эмулятор доступны. Если OpenClaw
пишет `ROS2 transport connected`, ROSClaw успешно связан с роботом.

### Telegram отвечает 404 Not Found

Это означает, что сохранён неверный или отозванный BotFather-токен. Получите новый токен:

1. Откройте `@BotFather`.
2. Выполните `/mybots` и выберите бота.
3. Откройте `API Token`.
4. При необходимости нажмите `Revoke current token`, затем получите новый.
5. Повторно выполните:

```bash
TELEGRAM_BOT_TOKEN='<новый токен>' ./scripts/configure_telegram.sh
```

Токен должен выглядеть как `123456789:AA...`. Username бота и ссылка `t.me/...` не являются
токеном.

## Проверка

```bash
PYTHONPATH=ros2_ws/src/demo_robot python3 -m unittest discover \
  -s ros2_ws/src/demo_robot/test -p 'test_*.py'
docker compose config
```
