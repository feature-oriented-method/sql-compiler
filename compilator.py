#!/usr/bin/env python3
"""
Unified SQL Compiler
Объединяет функционал compiler_1 и compiler_2 для обработки YAML файлов
"""

import argparse
import sys
import yaml
import os
from pathlib import Path
from core import find_sql_nodes, get_sql_dependencies, sql_resover, sql_list_resolver


def process_features(features_file):
    """
    Обрабатывает файл с фичами (аналогично compiler_1)
    
    Args:
        features_file (str): Путь к файлу с фичами (example_for_compilation.yaml)
        
    Returns:
        dict: Обработанные данные с SQL узлами и зависимостями
    """
    try:
        # Читаем файл с фичами
        with open(features_file, 'r', encoding='utf-8') as file:
            features_data = yaml.safe_load(file)
        
        if features_data is None:
            raise ValueError(f"Файл {features_file} пуст или содержит неверный YAML")
        
        # Обрабатываем данные (аналогично compiler_1)
        result = find_sql_nodes(features_data)
        result = get_sql_dependencies(result)
        
        return result
        
    except FileNotFoundError:
        raise FileNotFoundError(f"Файл {features_file} не найден")
    except yaml.YAMLError as e:
        raise yaml.YAMLError(f"Ошибка парсинга YAML: {e}")


def process_target(target_file, features_data, output_dir):
    """
    Обрабатывает целевой файл (аналогично compiler_2)
    
    Args:
        target_file (str): Путь к целевому файлу (target.yaml)
        features_data (dict): Обработанные данные с фичами
        output_dir (str): Путь к папке для генерации файлов
        
    Returns:
        dict: Обработанные целевые данные
    """
    try:
        # Читаем целевой файл
        with open(target_file, 'r', encoding='utf-8') as file:
            target_data = yaml.safe_load(file)
        
        if target_data is None:
            raise ValueError(f"Файл {target_file} пуст или содержит неверный YAML")
        
        # Обрабатываем данные (аналогично compiler_2)
        for dataset in target_data['datasets'].values():
            dataset['sql'] = sql_list_resolver(features_data, dataset['features'])
        
        return target_data
        
    except FileNotFoundError:
        raise FileNotFoundError(f"Файл {target_file} не найден")
    except yaml.YAMLError as e:
        raise yaml.YAMLError(f"Ошибка парсинга YAML: {e}")


def save_templates(features_data, output_dir):
    """
    Сохраняет templates.yaml (аналогично test_result.yaml из compiler_1)
    
    Args:
        features_data (dict): Обработанные данные с фичами
        output_dir (str): Путь к папке для сохранения
    """
    templates_file = os.path.join(output_dir, 'templates.yaml')
    
    with open(templates_file, 'w', encoding='utf-8') as file:
        yaml.dump(features_data, file, default_flow_style=False, 
                 allow_unicode=True, sort_keys=False)
    
    print(f"Templates сохранены в файл: {templates_file}")


def save_result(target_data, output_dir):
    """
    Сохраняет result.yaml (аналогично output_file из compiler_2)
    
    Args:
        target_data (dict): Обработанные целевые данные
        output_dir (str): Путь к папке для сохранения
    """
    result_file = os.path.join(output_dir, 'result.yaml')
    
    with open(result_file, 'w', encoding='utf-8') as file:
        yaml.dump(target_data, file, default_flow_style=False, 
                 allow_unicode=True, sort_keys=False)
    
    print(f"Результат сохранен в файл: {result_file}")


def main():
    """Основная функция с парсингом аргументов командной строки"""
    parser = argparse.ArgumentParser(
        description='Unified SQL Compiler - объединенный функционал compiler_1 и compiler_2',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры использования:
  python compilator.py features.yaml target.yaml output_dir/
  python compilator.py -f features.yaml -t target.yaml -o output_dir/
  python compilator.py --features features.yaml --target target.yaml --output output_dir/
        """
    )
    
    parser.add_argument(
        'features_file',
        nargs='?',
        help='Путь к файлу с фичами (example_for_compilation.yaml)'
    )
    
    parser.add_argument(
        'target_file',
        nargs='?',
        help='Путь к целевому файлу (target.yaml)'
    )
    
    parser.add_argument(
        'output_dir',
        nargs='?',
        help='Путь к папке для генерации файлов'
    )
    
    parser.add_argument(
        '-f', '--features',
        dest='features_file_alt',
        help='Путь к файлу с фичами (альтернативный способ)'
    )
    
    parser.add_argument(
        '-t', '--target',
        dest='target_file_alt',
        help='Путь к целевому файлу (альтернативный способ)'
    )
    
    parser.add_argument(
        '-o', '--output',
        dest='output_dir_alt',
        help='Путь к папке для генерации файлов (альтернативный способ)'
    )
    
    args = parser.parse_args()
    
    # Определяем пути к файлам
    features_file = args.features_file_alt or args.features_file
    target_file = args.target_file_alt or args.target_file
    output_dir = args.output_dir_alt or args.output_dir
    
    # Проверяем, что все параметры указаны
    if not features_file:
        print("Ошибка: Не указан файл с фичами")
        parser.print_help()
        sys.exit(1)
    
    if not target_file:
        print("Ошибка: Не указан целевой файл")
        parser.print_help()
        sys.exit(1)
    
    if not output_dir:
        print("Ошибка: Не указана папка для генерации файлов")
        parser.print_help()
        sys.exit(1)
    
    try:
        # Создаем папку для выходных файлов, если она не существует
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        print("=== Обработка файла с фичами ===")
        features_data = process_features(features_file)
        print("Фичи успешно обработаны")
        
        print("\n=== Обработка целевого файла ===")
        target_data = process_target(target_file, features_data, output_dir)
        print("Целевой файл успешно обработан")
        
        print("\n=== Сохранение файлов ===")
        save_templates(features_data, output_dir)
        save_result(target_data, output_dir)
        
        print("\n=== Обработка завершена успешно ===")
        print(f"Сгенерированные файлы:")
        print(f"  - templates.yaml: {os.path.join(output_dir, 'templates.yaml')}")
        print(f"  - result.yaml: {os.path.join(output_dir, 'result.yaml')}")
        
    except FileNotFoundError as e:
        print(f"Ошибка: {e}")
        sys.exit(1)
    except yaml.YAMLError as e:
        print(f"Ошибка парсинга YAML: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Неожиданная ошибка: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
