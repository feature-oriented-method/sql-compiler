import yaml
from typing import Dict, Any, List
from pathlib import Path
from sqlglot import parse_one, exp
from sqlglot.expressions import Table, CTE, Subquery, Alias
from jinja2 import Template


def find_sql_nodes(yaml_data: Any, current_path: str = "") -> Dict[str, Dict[str, str]]:
    """
    Рекурсивно находит все узлы с атрибутом 'sql' в YAML структуре.
    
    Args:
        yaml_data: Данные YAML (словарь, список или примитив)
        current_path: Текущий путь в структуре
        
    Returns:
        Словарь, где ключ - путь до узла, значение - словарь с полем 'sql'
    """
    result = {}
    
    if isinstance(yaml_data, dict):
        # Проверяем, есть ли атрибут 'sql' в текущем узле
        if 'sql' in yaml_data:
            # Создаем путь для текущего узла
            node_path = current_path if current_path else "root"
            result[node_path] = {"sql": yaml_data['sql']}
            if 'sink' in yaml_data:
                result[node_path]['sink'] = yaml_data['sink']
        
        # Рекурсивно обходим все ключи словаря
        for key, value in yaml_data.items():
            if key != 'sql':  # Пропускаем уже обработанный атрибут sql
                new_path = f"{current_path}_{key}" if current_path else key
                nested_result = find_sql_nodes(value, new_path)
                result.update(nested_result)
                
    elif isinstance(yaml_data, list):
        # Обрабатываем списки
        for i, item in enumerate(yaml_data):
            new_path = f"{current_path}[{i}]" if current_path else f"[{i}]"
            nested_result = find_sql_nodes(item, new_path)
            result.update(nested_result)
    
    return result



def sql_to_jinja_template(sql, dialect=None):
    """
    Преобразует SQL-запрос в Jinja-шаблон, заменяя таблицы на параметры.
    Обрабатывает CTE, подзапросы и учитывает область видимости имен.
    
    Args:
        sql (str): Исходный SQL-запрос.
        dialect (str): Диалект SQL (например, 'bigquery', 'postgres').
        
    Returns:
        tuple: (jinja_template, replaced_tables) где:
            - jinja_template (str): Jinja-шаблон с переменными для таблиц
            - replaced_tables (list): Список замененных таблиц с их позициями
    """
    # Парсим запрос в AST
    tree = parse_one(sql, dialect=dialect)
    
    # Собираем все имена, которые определены в запросе (CTE и алиасы подзапросов)
    defined_names = set()
    
    # Находим все CTE
    for cte in tree.find_all(exp.CTE):
        if cte.alias:
            defined_names.add(cte.alias)
    
    # Находим все подзапросы с алиасами
    for subquery in tree.find_all(exp.Subquery):
        # Подзапрос может быть в FROM, JOIN или WHERE
        parent = subquery.parent
        if isinstance(parent, (exp.From, exp.Join)) and parent.alias:
            defined_names.add(parent.alias)
    
    # Функция для проверки, нужно ли заменять таблицу
    def should_replace_table(table_expr):
        # Получаем компоненты таблицы
        catalog = table_expr.args.get("catalog")
        db = table_expr.args.get("db")
        name = table_expr.args.get("this")
        
        # Если у таблицы есть каталог или база - это внешняя таблица
        if catalog or db:
            return True
            
        # Если это простое имя, проверяем, не определено ли оно в запросе
        if name and name.name not in defined_names:
            return True
            
        return False
    
    # Список для хранения информации о замененных таблицах
    replaced_tables = []
    
    # Заменяем таблицы, которые нужно заменить
    for table in tree.find_all(exp.Table):
        if should_replace_table(table):
            # Извлекаем части имени таблицы
            catalog = table.args.get("catalog")
            db = table.args.get("db")
            name = table.args.get("this")
            
            # Формируем оригинальное имя таблицы для записи
            original_name_parts = []
            if catalog:
                original_name_parts.append(str(catalog))
            if db:
                original_name_parts.append(str(db))
            if name:
                original_name_parts.append(str(name))
            
            original_table_name = ".".join(original_name_parts)
            
            # Формируем Jinja-переменную
            jinja_var_parts = []
            if catalog:
                jinja_var_parts.append(f"{catalog}")
            if db:
                jinja_var_parts.append(f"{db}")
            if name:
                jinja_var_parts.append(f"{name}")
            

            # Убираем лишние кавычки из переменных
            jinja_var = "{{ " + "_".join(jinja_var_parts).replace('"', '') + " }}"
            jinja_var2 = "_".join(jinja_var_parts).replace('"', '')
            
            # Записываем информацию о замене
            replaced_tables.append(jinja_var2)
            
            # Заменяем узел таблицы
            table.replace(exp.to_identifier(jinja_var))
    
    # Генерируем SQL с Jinja-переменными
    jinja_template = tree.sql(dialect=dialect).replace('"{{', '{{').replace('}}"', '}}')
    jinja_template = jinja_template.replace('{{', '( {{').replace('}}', '}} )')
    return jinja_template, replaced_tables


def get_sql_dependencies(nodes: Dict) -> Dict:

    for node in nodes.values():
        sql = node['sql']
        if 'sink' in node:
            continue
        tpl, dependencies = sql_to_jinja_template(sql)
        node['dependency'] = dependencies
        node['tpl'] = tpl
    return nodes



def sql_resover(nodes: Dict, node_name: str) -> str:
    node = nodes[node_name]

    if 'sink' in node:
        return node['sql']
    if 'sql_resolve' in node:
        return node['sql_resolve']
    tpl_var = {}
    for dependency in node['dependency']:
       tpl_var[dependency] = sql_resover(nodes, dependency)
       template = Template(node['tpl'])
       node['sql_resolve'] = template.render(**tpl_var)
    return node['sql_resolve'] 

def sql_list_resolver(nodes: Dict, node_names: List[str]) -> List[str]:
    sqls = {}
    for node_name in node_names:
        sqls[node_name] = sql_resover(nodes, node_name)
    
    sql_strs = [f'({sql}) as {name}' for name, sql in sqls.items()]
    result = 'SELECT * FROM ' + ' join '.join(sql_strs)
    return result