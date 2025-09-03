# SQL Compilator

Универсальный SQL компилятор, который объединяет функционал двух предыдущих версий (`compiler_1` и `compiler_2`) для обработки YAML файлов с SQL узлами и зависимостями.

## Описание

`compilator.py` - это основной инструмент для обработки YAML файлов, содержащих SQL узлы и их зависимости. Компилятор выполняет следующие функции:

1. **Анализ фич** - обрабатывает файл с SQL узлами, определяет зависимости между ними
2. **Генерация шаблонов** - создает Jinja2 шаблоны для SQL запросов
3. **Разрешение зависимостей** - строит SQL запросы с учетом иерархии зависимостей
4. **Формирование датасетов** - генерирует финальные SQL запросы для указанных датасетов

## Структура проекта

```
sql-compiler/
├── compilator.py          # Основной компилятор
├── core.py                # Ядро логики
├── yaml_processor.py      # Обработчик YAML файлов
├── requirements.txt        # Зависимости Python
├── README.md              # Документация
└── demo/                  # Демонстрационные файлы и примеры
    ├── features_meta.yaml # Файл с фичами (был example_for_compilation.yaml)
    ├── target.yaml        # Целевой файл с датасетами
    ├── output/            # Примеры выходных файлов
    ├── output2/           # Дополнительные примеры
    └── output3/           # Дополнительные примеры
```


## Структура входных файлов

### Файл с фичами (demo/features_meta.yaml)

Содержит определения SQL узлов с их зависимостями:

```yaml
feature_1:
  description: "Feature 1"
  sql: "SELECT * FROM feature_1"
  sink: "dapp"

feature_2:
  description: "Feature 2"
  sql: "SELECT * FROM feature_1"

feature_3:
  description: "Feature 3"
  sql: "SELECT * FROM feature_2 cross join feature_1"
```

**Поля:**
- `sql` - SQL запрос узла
- `sink` - (опционально) указывает, что узел является конечным
- `description` - описание фичи

### Целевой файл (demo/target.yaml)

Определяет датасеты и используемые в них фичи:

```yaml
datasets:
  dataset_1:
    features:
      - feature_1
      - feature_2
      - feature_3
    cron: '0 0 * * *'
  dataset_2:
    features:
      - feature_3
    cron: '0 0 * * *'
```

**Поля:**
- `features` - список используемых фич
- `cron` - расписание выполнения

## Выходные файлы

### templates.yaml

Содержит обработанные фичи с зависимостями и шаблонами:

```yaml
feature_1:
  sql: SELECT * FROM feature_1
  sink: dapp

feature_2:
  sql: SELECT * FROM feature_1
  dependency:
    - feature_1
  tpl: SELECT * FROM ( {{ feature_1 }} )
  sql_resolve: SELECT * FROM ( SELECT * FROM feature_1 )

feature_3:
  sql: SELECT * FROM feature_2 cross join feature_1
  dependency:
    - feature_2
    - feature_1
  tpl: SELECT * FROM ( {{ feature_2 }} ) CROSS JOIN ( {{ feature_1 }} )
  sql_resolve: SELECT * FROM ( SELECT * FROM ( SELECT * FROM feature_1 ) ) CROSS JOIN ( SELECT * FROM feature_1 )
```

**Поля:**
- `sql` - исходный SQL запрос
- `dependency` - список зависимостей
- `tpl` - Jinja2 шаблон с переменными
- `sql_resolve` - разрешенный SQL запрос
- `sink` - флаг конечного узла

### result.yaml

Содержит финальные SQL запросы для датасетов:

```yaml
datasets:
  dataset_1:
    features:
      - feature_1
      - feature_2
      - feature_3
    cron: 0 0 * * *
    sql: SELECT * FROM (SELECT * FROM feature_1) as feature_1 join (SELECT * FROM ( SELECT * FROM feature_1 )) as feature_2 join (SELECT * FROM ( SELECT * FROM ( SELECT * FROM feature_1 ) ) CROSS JOIN ( SELECT * FROM feature_1 )) as feature_3
  dataset_2:
    features:
      - feature_3
    cron: 0 0 * * *
    sql: SELECT * FROM (SELECT * FROM ( SELECT * FROM ( SELECT * FROM feature_1 ) ) CROSS JOIN ( SELECT * FROM feature_1 )) as feature_3
```

## Использование

### Базовый синтаксис

```bash
python3 compilator.py <файл_с_фичами> <целевой_файл> <папка_для_выхода>
```

### Примеры

```bash
# Использование демонстрационных файлов
python3 compilator.py demo/features_meta.yaml demo/target.yaml demo/output/

# Позиционные аргументы
python3 compilator.py features.yaml target.yaml output/

# С использованием флагов
python3 compilator.py -f features.yaml -t target.yaml -o output/
python3 compilator.py --features features.yaml --target target.yaml --output output/
```

### Параметры

- `-f, --features` - путь к файлу с фичами
- `-t, --target` - путь к целевому файлу  
- `-o, --output` - путь к папке для генерации файлов
- `-h, --help` - показать справку

## Демонстрация

В папке `demo/` находятся готовые примеры для тестирования компилятора:

- **features_meta.yaml** - пример файла с фичами
- **target.yaml** - пример целевого файла с датасетами
- **output/**, **output2/**, **output3/** - примеры сгенерированных выходных файлов

Для быстрого тестирования используйте:

```bash
python3 compilator.py demo/features_meta.yaml demo/target.yaml demo/test_output/
```

## Алгоритм работы

1. **Чтение файла с фичами**
   - Парсинг YAML
   - Поиск SQL узлов
   - Определение зависимостей

2. **Обработка зависимостей**
   - Создание Jinja2 шаблонов
   - Замена таблиц на переменные
   - Разрешение SQL запросов

3. **Обработка целевого файла**
   - Чтение датасетов
   - Разрешение SQL для каждой фичи
   - Формирование итоговых запросов

4. **Генерация выходных файлов**
   - `templates.yaml` - шаблоны и зависимости
   - `result.yaml` - финальные SQL запросы

## Требования

- Python 3.6+
- PyYAML
- sqlglot
- Jinja2

## Установка зависимостей

```bash
pip install -r requirements.txt
```

## Обработка ошибок

Компилятор корректно обрабатывает следующие ошибки:
- Файл не найден
- Неверный формат YAML
- Отсутствующие обязательные параметры
- Ошибки в SQL синтаксисе

## Примеры использования

### Простой случай

```bash
# Создание выходной папки и генерация файлов
python3 compilator.py features.yaml target.yaml ./output/
```

### Использование демо файлов

```bash
# Тестирование с готовыми примерами
python3 compilator.py demo/features_meta.yaml demo/target.yaml ./my_output/
```

### Автоматическое создание папок

Если указанная выходная папка не существует, она будет создана автоматически.

### Логирование

Компилятор выводит подробную информацию о процессе обработки:
- Статус обработки фич
- Статус обработки целевого файла
- Пути к сгенерированным файлам
- Ошибки и предупреждения
