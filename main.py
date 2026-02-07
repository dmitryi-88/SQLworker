import csv
import sqlite3
from logger import log
import re

class DataBase:
    """
    Менеджер контекста для считывания базы данных
    """
    def __init__(self, filename: str, use_row_factory=False):
        self.filename = filename
        self.file = None
        self.mode = use_row_factory

    def __enter__(self):
        """
        Соединение с Базой данных, в зависимости от режима (mode) 'курсор'
        будет возвращать строки как кортежи или как словари.
        :return: Self
        """
        try:
            if not self.mode:
                self.file = sqlite3.connect(self.filename)
                return self

            self.file = sqlite3.connect(self.filename)
            self.file.row_factory = sqlite3.Row
            return self

        except Exception as e:
            log.error(e)
            raise e

    def __exit__(self, exc_type, exc_val, exc_tb):
        """
        Делаем коммит и закрываем БД, если есть ошибка, фиксируем в лог-файл, программа аварийно закончиться.
        """
        if exc_type:
            log.error(f'Тип ошибки: {exc_type}\nИсключение: {exc_val}')

        if self.file:
            self.file.commit()
            self.file.close()
            log.info(f'Работа с базой данных {self.filename} завершена.')

        return False

    def sql_execute(self, text: str):
        """
        :param text: sql-запрос
        :return: <class 'sqlite3.Cursor'>
        """
        try:
            cursor = self.file.cursor().execute(text)
            return cursor

        except Exception as e:
            log.error(f'Ошибка в методе {self.sql_execute.__name__}: {e}')
            raise e

    @staticmethod
    def writer_to_csv(sql_list: list, csv_file_name):
        """
        Функция для записи в файл csv.
        :param sql_list: Текст для записи в файл
        :param csv_file_name: "Название файла".csv
        :return:
        """
        with open(csv_file_name, 'w', newline='', encoding='utf-8') as f:
            try:
                writer = csv.writer(f)
                writer.writerows(sql_list)

            except Exception as e:
                log.error(e)
                raise e


class DatabaseFuncs:
    """
    Методы для работы с базами данных.
    """
    def __init__(self, mode, db_name, sql_request, csv_file_name):
        self.__mode = self.mode = mode
        self.__db_name = self.db_name = db_name
        self.__sql_request = sql_request
        self.__csv_file_name = self.csv_file_name = csv_file_name
        self.move = {
            'load': self.load_db,
            'create': self.create_db,
            'insert': self.insert_into_db
        }
        self.run()

    def run(self):
        if not self.mode:
            err = 'Необходимо выбрать режим работы: load, create insert'
            log.error(err)
            raise Exception(err)

        if self.mode in ['create', 'insert']:
            self.create_db(self.db_name, self.sql_request)
        else:
            self.move[self.mode](self.__db_name, self.__sql_request, self.csv_file_name)

    @property
    def mode(self):
        return self.__mode

    @mode.setter
    def mode(self, x):
        self.__mode = x if x in ['load', 'create', 'insert'] else None

    @property
    def db_name(self):
        return self.__db_name

    @db_name.setter
    def db_name(self, x):
        db_pattern = r'^.+\.(db|sqlite|db3|sqlite3)$'
        if not re.fullmatch(db_pattern, x):
            self.__db_name = x + '.db'
        else:
            self.__db_name = x

    @property
    def sql_request(self):
        return self.__sql_request

    @sql_request.setter
    def sql_request(self, x):
        self.__sql_request = x

    @property
    def csv_file_name(self):
        return self.__csv_file_name

    @csv_file_name.setter
    def csv_file_name(self, x):
        csv_pattern = r'^.+\.csv$'
        if not re.fullmatch(csv_pattern, x):
            self.__csv_file_name = x + '.csv'
        else:
            self.__csv_file_name = x

    @staticmethod
    def load_db(db_name: str, sql_req: str, csv_file_name: str) -> None:
        """
        Загрузка таблицы из существующей базы данных и ее экспорт в файл csv.
        :param db_name: Имя БД
        :param sql_req: sql-запрос
        :param csv_file_name: <имя файла>.csv
        :return: None
        """
        with DataBase(db_name, True) as db:
            cursor = db.sql_execute(sql_req)
            head = tuple(*[row.keys() for i, row in enumerate(cursor) if i < 1])

        with DataBase(db_name) as db:
            cursor = db.sql_execute(sql_req)
            row_list = cursor.fetchall()
            row_list.insert(0, head)

            db.writer_to_csv(row_list, csv_file_name)

            # for row in row_list:
            #     print(*row)

    @staticmethod
    def create_db(db_name: str, sql_req: str) -> None:
        """
        Создает базу данных.
        :param db_name: Имя для БД
        :param sql_req: sql-запрос для создания БД
        :return: None
        """
        with DataBase(db_name) as db:
            db.sql_execute(sql_req)

    @staticmethod
    def insert_into_db(db_name: str, sql_req: str) -> None:
        """
        Добавляет в существующую БД строки и экспортирует ее в csv файл.
        :param db_name: Имя БД
        :param sql_req: sql-запрос для вставки данных в таблицу
        :return: None
        """
        with DataBase(db_name) as db:
            db.sql_execute(sql_req)


class SqlPrompt:
    """
    Класс каждый объект которого новая база данных
    """
    def __init__(self, name, csv_name):
        self.base_name = name
        self.csv_name = csv_name
        self.table_name = None

    def create_table(self, table_name: str, sql: str):
        try:
            prompt = (f'CREATE TABLE {table_name} ('
                      f'{sql}'
                      f');')
            DatabaseFuncs('create', self.base_name, prompt, self.csv_name)
            log.info(f'Создана база данных: "{self.base_name}";\n'
                     f'Создана таблица: "{table_name}"')

        except Exception as e:
            log.error(e)

    def insert_into_table(self, table_name: str, columns, rows):
        try:
            prompt = (f'INSERT INTO {table_name} {columns}'
                      f'VALUES {rows};')

            DatabaseFuncs('insert', self.base_name, prompt, self.csv_name)
            log.info(f'В таблице "{table_name}" заполнены колонки {columns}.')

        except Exception as e:
            log.error(e)

    def load_table(self, table_name: str, _select: str, _where=None, _order_by=None):
        try:
            if not _where and not _order_by:
                prompt = f'SELECT {_select} FROM {table_name}'

            elif _where and not _order_by:
                prompt = f'SELECT {_select} FROM {table_name} WHERE {_where}'

            elif _order_by and not _where:
                prompt = f'SELECT {_select} FROM {table_name} ORDER BY {_order_by}'

            else:
                prompt = f'SELECT {_select} FROM {table_name} WHERE {_where} ORDER BY {_order_by}'

            DatabaseFuncs('load', self.base_name, prompt, self.csv_name)
            log.info(f'Данные "{_select}" записаны в файл "{self.csv_name}" с таблицы "{table_name}"')

        except Exception as e:
            log.error(e)


# ======================================================================================================================
# Примеры использования:

# names = SqlPrompt('new', 'new_base_result')
# names.create_table(
#     'imena',
#     'id INTEGER PRIMARY KEY,'
#     'name TEXT NOT NULL,'
#     'surname TEXT NOT NULL,'
#     'age INTEGER NOT NULL'
# )
#
# names.insert_into_table(
#     'imena',
#     '(name, surname, age)',
#     '("Dmitryi", "Dmitrievich", 21),'
#     '("Julia", "Julievna", 20),'
#     '("Ivan", "Ivanov", 25),'
#     '("Alice", "Alisovna", 23)'
# )
#
# names.load_table(
#     'imena',
#     '*'
# )
#
# names.create_table(
#     'price',
#     'id INTEGER PRIMARY KEY,'
#     'Наименование TEXT NOT NULL,'
#     'Цена INTEGER NOT NULL'
# )
#
# names.insert_into_table(
#     'price',
#     '(Наименование, Цена)',
#     '("Бананы", 100),'
#     '("Клубника", 200),'
#     '("Орехи", 300)'
# )
#
# names.load_table(
#     'price',
#     'Цена',
#     'Цена < 200'
# )