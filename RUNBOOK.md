# Подробная инструкция запуска OpenClaw ROS 2 Demo Robot

## 1. Назначение стенда

Стенд демонстрирует управление эмулированным мобильным роботом командами на естественном
языке. Пользователь отправляет команду через Telegram или CLI OpenClaw, OpenClaw выбирает
ROS 2-инструмент, а разработанный эмулятор выполняет перемещение и публикует координаты.

Схема прохождения команды:

```text
Telegram или openclaw agent
  -> OpenClaw Gateway
  -> skill control-demo-robot
  -> ROSClaw
  -> rosbridge (ws://localhost:9090)
  -> ROS 2-сервис
  -> узел /demo_robot
```

## 2. Что необходимо установить

- macOS;
- Docker Desktop;
- OpenClaw CLI;
- Telegram для управления через бота;
- аккаунт и API-ключ OpenRouter либо другой поддерживаемый OpenClaw провайдер модели.

ROS 2 отдельно на macOS устанавливать не нужно. ROS 2 Jazzy, rosbridge и эмулятор находятся
в Docker-контейнере `openclaw-robot`.

Проверка основных программ:

```bash
docker --version
docker compose version
openclaw --version
```

## 3. Где получить необходимые данные

### Telegram Bot Token

1. Открыть официального бота `@BotFather`.
2. Выполнить `/newbot` и пройти создание бота.
3. Скопировать выданный API token формата `123456789:AA...`.
4. Не добавлять токен в Git и не показывать в тексте курсовой.

Если токен раскрыт, в `@BotFather` нужно выбрать бота, открыть `API Token`, отозвать старый
токен и получить новый.

### OpenRouter API Key

1. Зарегистрироваться на [OpenRouter](https://openrouter.ai/).
2. Открыть [раздел API Keys](https://openrouter.ai/settings/keys).
3. Создать ключ формата `sk-or-v1-...`.
4. Добавить ключ в OpenClaw через команду:

```bash
openclaw models auth paste-token --provider openrouter
```

Для управления роботом модель должна поддерживать tool use. Автоматический поиск бесплатной
совместимой модели:

```bash
openclaw models scan --set-default --yes --no-input --max-candidates 3
openclaw models status
```

Список бесплатных моделей и их доступность меняются. Ошибка `No endpoints found that support
tool use` означает, что выбранная модель не умеет вызывать инструменты. Ошибка `401` означает
недействительный API-ключ.

## 4. Первоначальная настройка

Все команды выполнять из каталога проекта:

```bash
cd /Users/alex/Documents/openclawSKILL
chmod +x scripts/*.sh skills/control-demo-robot/scripts/robotctl.sh
```

Установить skill:

```bash
./scripts/install_skill.sh
openclaw skills info control-demo-robot
```

Установить и настроить ROSClaw:

```bash
./scripts/install_rosclaw.sh
openclaw plugins doctor
```

Настроить Telegram, подставив токен BotFather только в терминале:

```bash
TELEGRAM_BOT_TOKEN='<TOKEN>' ./scripts/configure_telegram.sh
openclaw channels status --probe
```

## 5. Обычный запуск

Запустить Docker Desktop. Затем открыть два терминала.

Терминал 1, ROS 2 и робот:

```bash
cd /Users/alex/Documents/openclawSKILL
./scripts/demo.sh
```

Терминал 2, OpenClaw и Telegram:

```bash
openclaw gateway run
```

В логе Gateway должны появиться:

```text
RosClaw plugin loaded successfully
ROS2 transport connected (mode: rosbridge)
```

Открыть визуализацию:

```text
http://localhost:8080
```

Примеры команд боту:

```text
Проедь вперёд на 1 метр и сообщи координаты
Поверни направо на 90 градусов
Проедь назад на 0.5 метра
Где находится робот?
Остановись
Сбрось позицию
```

Проверка OpenClaw без Telegram:

```bash
openclaw agent --agent main --message "Проедь вперёд на 1 метр и сообщи координаты"
```

## 6. Как доказать, что робот работает внутри ROS 2

Все следующие команды обращаются к ROS 2 CLI внутри контейнера, а не к веб-странице.

Показать запущенные ROS 2-узлы:

```bash
docker exec openclaw-robot bash -lc \
  'source /opt/ros/jazzy/setup.bash && source /ros2_ws/install/setup.bash && ros2 node list'
```

В результате должны присутствовать `/demo_robot` и `/rosbridge_websocket`.

Показать интерфейсы узла:

```bash
docker exec openclaw-robot bash -lc \
  'source /opt/ros/jazzy/setup.bash && source /ros2_ws/install/setup.bash && ros2 node info /demo_robot'
```

Показать топики и сервисы:

```bash
docker exec openclaw-robot bash -lc \
  'source /opt/ros/jazzy/setup.bash && source /ros2_ws/install/setup.bash && ros2 topic list'

docker exec openclaw-robot bash -lc \
  'source /opt/ros/jazzy/setup.bash && source /ros2_ws/install/setup.bash && ros2 service list'
```

Ключевые топики: `/odom`, `/tf`, `/robot_pose`, `/robot_status`, `/battery_state`,
`/joint_states`, `/cmd_vel`.

Ключевые сервисы: `/move_distance`, `/rotate_angle`, `/stop`, `/reset_pose`.

Получить одно сообщение состояния непосредственно из ROS 2:

```bash
docker exec openclaw-robot bash -lc \
  'source /opt/ros/jazzy/setup.bash && source /ros2_ws/install/setup.bash && ros2 topic echo /robot_status --once'
```

Вызвать движение непосредственно через ROS 2-сервис:

```bash
docker exec openclaw-robot bash -lc \
  "source /opt/ros/jazzy/setup.bash && source /ros2_ws/install/setup.bash && ros2 service call /move_distance demo_robot_interfaces/srv/MoveDistance '{distance_m: 1.0}'"
```

После вызова повторный `ros2 topic echo /robot_status --once` должен показать изменение
координаты `x`. Это подтверждает, что движение рассчитывается ROS 2-узлом, а веб-интерфейс
только отображает опубликованное состояние.

## 7. Как работает localhost-интерфейс

Контейнер публикует на macOS два порта:

- `localhost:8080` — обычный HTTP-сервер со статической страницей `web/index.html`;
- `localhost:9090` — WebSocket-сервер rosbridge, подключённый к ROS 2.

Браузер загружает страницу с порта `8080`, затем JavaScript открывает WebSocket
`ws://localhost:9090`. Страница подписывается через rosbridge на `/robot_status`, рисует
траекторию на HTML Canvas и вызывает ROS 2-сервисы при нажатии кнопок.

Проверка связи:

1. При работающем rosbridge страница показывает `ROS 2 подключён`.
2. После остановки контейнера страница показывает `переподключение...`.
3. После ROS 2 service call координаты и траектория на странице изменяются.

Gazebo в проекте не используется. Gazebo является отдельным физическим 3D-симулятором.
Здесь физическая модель намеренно упрощена и реализована в узле `/demo_robot`, а собственная
веб-страница используется как лёгкая 2D-визуализация ROS 2-состояния.

## 8. Остановка и диагностика

Остановить Gateway: нажать `Ctrl+C` в его терминале.

Остановить контейнер:

```bash
cd /Users/alex/Documents/openclawSKILL
docker compose down
```

Основная диагностика:

```bash
docker compose ps
docker compose logs --tail=100
openclaw models status
openclaw skills info control-demo-robot
openclaw plugins doctor
openclaw channels status --probe
```

Автоматические проверки проекта:

```bash
PYTHONPATH=ros2_ws/src/demo_robot python3 -m unittest discover \
  -s ros2_ws/src/demo_robot/test -p 'test_*.py'
docker compose config
```
