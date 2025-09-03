#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Обработчик YAML файлов с SQL запросами.
Преобразует SQL в Jinja шаблоны и добавляет информацию о зависимостях.
"""

import yaml
from typing import Dict, Any, List
from core import analyze_yaml_string, sql_to_jinja_template


def process_yaml_with_sql_conversion(yaml_content: str) -> Dict[str, Any]:
    """
    Обрабатывает YAML строку, анализирует SQL узлы и преобразует их в Jinja шаблоны.
    
    Args:
        yaml_content (str): Содержимое YAML в виде строки
        
    Returns:
        Dict[str, Any]: Обработанный словарь с добавленными полями 'tpl' и 'dependency'
    """
    # Анализируем YAML и находим все SQL узлы
      = analyze_yaml_string(yaml_content)
    
    if not sql_nodes:
        print("SQL узлы не найдены в YAML")
        return {}
    
    # Загружаем YAML в словарь для обработки
    yaml_data = yaml.safe_load(yaml_content)
    
    # Обрабатываем каждый найденный SQL узел
    for node_path, node_info in sql_nodes.items():
        # Получаем SQL запрос
        sql_query = node_info.get('sql', '')
        
        if not sql_query:
            continue
            
        # Определяем диалект SQL (если указан)
        dialect = None
        
        # Находим соответствующий узел в исходных данных и добавляем к нему поля
        path_parts = node_path.split('.')
        current_node = yaml_data
        
        # Проходим по пути до нужного узла
        for part in path_parts[:-1]:
            if part in current_node:
                current_node = current_node[part]
            else:
                break
        
        # Если это последняя часть пути, добавляем поля
        if path_parts[-1] in current_node:
            target_node = current_node[path_parts[-1]]
            
            # Проверяем, есть ли диалект в узле
            if 'dialect' in target_node:
                dialect = target_node['dialect']
            
            # Преобразуем SQL в Jinja шаблон
            try:
                jinja_template, dependencies = sql_to_jinja_template(sql_query, dialect)
                
                # Добавляем результаты к узлу
                target_node['tpl'] = jinja_template
                target_node['dependency'] = dependencies
                
                print(f"Обработан узел: {node_path}")
                print(f"  SQL: {sql_query[:100]}...")
                print(f"  Jinja шаблон: {jinja_template[:100]}...")
                print(f"  Зависимости: {dependencies}")
                print("-" * 50)
                
            except Exception as e:
                print(f"Ошибка при обработке SQL в узле {node_path}: {e}")
                # Добавляем информацию об ошибке
                target_node['tpl'] = f"ERROR: {str(e)}"
                target_node['dependency'] = []
    
    return yaml_data


def process_yaml_file(file_path: str) -> Dict[str, Any]:
    """
    Обрабатывает YAML файл, анализирует SQL узлы и преобразует их в Jinja шаблоны.
    
    Args:
        file_path (str): Путь к YAML файлу
        
    Returns:
        Dict[str, Any]: Обработанный словарь с добавленными полями 'tpl' и 'dependency'
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            yaml_content = file.read()
        
        return process_yaml_with_sql_conversion(yaml_content)
        
    except FileNotFoundError:
        print(f"Ошибка: Файл {file_path} не найден")
        return {}
    except Exception as e:
        print(f"Ошибка при чтении файла: {e}")
        return {}


def save_processed_yaml(data: Dict[str, Any], output_file: str) -> None:
    """
    Сохраняет обработанные данные в новый YAML файл.
    
    Args:
        data (Dict[str, Any]): Обработанные данные
        output_file (str): Путь к выходному файлу
    """
    try:
        with open(output_file, 'w', encoding='utf-8') as file:
            yaml.dump(data, file, default_flow_style=False, 
                     allow_unicode=True, sort_keys=False)
        print(f"Обработанные данные сохранены в {output_file}")
    except Exception as e:
        print(f"Ошибка при сохранении файла: {e}")


def main():
    """Основная функция для демонстрации работы."""
    # Пример использования
    yaml_content = """
database:
  name: "analytics_db"
  version: "2.0"
  
queries:
  user_analytics:
    description: "Аналитика пользователей"
    sql: "SELECT u.name, u.email, COUNT(o.id) as order_count FROM users u LEFT JOIN orders o ON u.id = o.user_id GROUP BY u.id, u.name, u.email"
    
  revenue_report:
    description: "Отчет по выручке"
    sql: "SELECT DATE(created_at) as date, SUM(amount) as revenue FROM transactions WHERE status = 'completed' GROUP BY DATE(created_at) ORDER BY date"
    """
    
    print("Обработка YAML строки...")
    processed_data = process_yaml_with_sql_conversion(yaml_content)
    
    print("\nРезультат обработки:")
    print("=" * 50)
    
    # Выводим результаты
    if processed_data:
        for key, value in processed_data.items():
            if isinstance(value, dict) and 'queries' in value:
                queries = value['queries']
                for query_name, query_info in queries.items():
                    print(f"\nЗапрос: {query_name}")
                    print(f"Описание: {query_info.get('description', 'N/A')}")
                    print(f"SQL: {query_info.get('sql', 'N/A')}")
                    print(f"Jinja шаблон: {query_info.get('tpl', 'N/A')}")
                    print(f"Зависимости: {query_info.get('dependency', [])}")
                    print("-" * 30)
    
    # Сохраняем результат в файл
    save_processed_yaml(processed_data, "processed_output.yaml")


if __name__ == "__main__":
    main()
