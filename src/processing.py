# Импортируем pandas для работы с таблицами
import pandas as pd

# Импортируем os для работы с путями к файлам
import os

# Импортируем load_dotenv для чтения переменных из .env
from dotenv import load_dotenv

# Импортируем критерий хи-квадрат для проверки гипотез
from scipy.stats import chi2_contingency

# Импортируем библиотеку для корреляционного анализа
import phik


# Создаём класс для загрузки и обработки данных
class DataProcessor:

    # Инициализируем объект класса
    def __init__(self):
        pass

    # Загружаем основной CSV-файл
    def load_data(self, file_path):
        self.df = pd.read_csv(file_path)

        return self.df

    # Загружаем файл с курсами валют
    def load_currency_data(self, file_path):
        self.currency_df = pd.read_csv(file_path)

        return self.currency_df

    # Выполняем предобработку данных
    def preprocess_data(self):

        # Преобразуем даты в формат datetime
        self.df['order_dt'] = pd.to_datetime(self.df['order_dt'])
        self.df['order_ts'] = pd.to_datetime(self.df['order_ts'])
        self.currency_df['data'] = pd.to_datetime(self.currency_df['data'])

        # Объединяем заказы с таблицей курсов валют
        self.df = self.df.merge(
            self.currency_df[['data', 'nominal', 'curs']],
            left_on='order_dt',
            right_on='data',
            how='left'
        )

        # Создаём столбец с выручкой в рублях
        self.df['revenue_rub'] = self.df['revenue']

        # Выбираем заказы в тенге
        kzt_mask = self.df['currency_code'] == 'kzt'

        # Пересчитываем выручку из тенге в рубли
        self.df.loc[kzt_mask, 'revenue_rub'] = (
            self.df.loc[kzt_mask, 'revenue'] *
            self.df.loc[kzt_mask, 'curs'] /
            self.df.loc[kzt_mask, 'nominal']
        )

        # Удаляем вспомогательные столбцы с курсами валют
        self.df = self.df.drop(columns=['data', 'nominal', 'curs'])

        # Удаляем полные дубликаты
        self.df = self.df.drop_duplicates()

        # Удаляем повторные записи по содержательным признакам
        duplicate_columns = [
            'user_id',
            'order_ts',
            'device_type_canonical',
            'service_name',
            'event_id',
            'tickets_count',
            'revenue_rub'
        ]

        self.df = self.df.drop_duplicates(
            subset=duplicate_columns
        )

        # Исключаем заказы с отрицательной выручкой
        self.df = self.df[self.df['revenue_rub'] >= 0]

        # Рассчитываем 99-й перцентиль выручки
        revenue_limit = self.df['revenue_rub'].quantile(0.99)

        # Исключаем заказы с выручкой выше 99-го перцентиля
        self.df = self.df[
            self.df['revenue_rub'] <= revenue_limit
        ]

        # Сортируем заказы по времени внутри каждого пользователя
        self.df = self.df.sort_values(
            ['user_id', 'order_ts', 'order_id']
        ).copy()

        # Пересчитываем количество дней между заказами
        self.df['days_since_prev'] = (
            self.df.groupby('user_id')['order_dt'].diff().dt.days
        )

        return self.df

    # Создаём профиль каждого пользователя
    def create_user_profile(self):

        # Сортируем заказы по времени совершения
        self.df = self.df.sort_values('order_ts')

        # Строим профиль каждого пользователя
        self.user_profile = self.df.groupby(
            'user_id',
            as_index=False
        ).agg(
            first_order_date=('order_dt', 'first'),
            last_order_date=('order_dt', 'last'),
            first_device=('device_type_canonical', 'first'),
            first_region=('region_name', 'first'),
            first_event_type=('event_type_main', 'first'),
            total_orders=('order_id', 'count'),
            avg_revenue_rub=('revenue_rub', 'mean'),
            avg_days_between_orders=('days_since_prev', 'mean')
        )

        # Добавляем признак повторной покупки
        self.user_profile['is_two'] = (
            self.user_profile['total_orders'] >= 2
        ).astype(int)

        return self.user_profile

    # Рассчитываем возвраты пользователей по сегментам
    def retention_by_segments(self):

        # Определяем признаки для сегментации
        segment_columns = [
            'first_event_type',
            'first_device',
            'first_region'
        ]

        # Создаём словарь для хранения результатов
        self.retention_results = {}

        # Рассчитываем количество пользователей и долю вернувшихся
        for column in segment_columns:

            retention = self.user_profile.groupby(column).agg(
                users_count=('user_id', 'count'),
                repeat_users=('is_two', 'sum'),
                return_share=('is_two', 'mean')
            ).reset_index()

            # Переводим долю в проценты
            retention['return_share'] = (
                retention['return_share'] * 100
            )

            # Сортируем сегменты по количеству пользователей
            retention = retention.sort_values(
                'users_count',
                ascending=False
            )

            self.retention_results[column] = retention

        return self.retention_results

    # Проверяем статистическую значимость различий между сегментами
    def hypothesis_testing(self):

        # Определяем признаки для проверки гипотез
        segment_columns = [
            'first_event_type',
            'first_device',
            'first_region'
        ]

        # Создаём словарь для результатов проверки
        self.hypothesis_results = {}

        # Проверяем каждый признак
        for column in segment_columns:

            # Формируем таблицу сопряжённости
            contingency_table = pd.crosstab(
                self.user_profile[column],
                self.user_profile['is_two']
            )

            # Проводим проверку хи-квадрат
            chi2, p_value, degrees, expected = chi2_contingency(
                contingency_table
            )

            # Сохраняем результаты
            self.hypothesis_results[column] = {
                'chi2': chi2,
                'p_value': p_value,
                'degrees': degrees
            }

        return self.hypothesis_results

    # Выполняем корреляционный анализ
    def correlation_analysis(self):

        # Исключаем идентификатор пользователя
        profile_for_correlation = self.user_profile.drop(
            columns=['user_id']
        )

        # Рассчитываем корреляционную матрицу
        self.correlation_matrix = profile_for_correlation.phik_matrix(
            interval_cols=[
                'total_orders',
                'avg_revenue_rub',
                'avg_days_between_orders'
            ]
        )

        # Выделяем связь признаков с количеством заказов
        self.order_correlations = (
            self.correlation_matrix['total_orders']
            .sort_values(ascending=False)
        )

        # Создаём сегменты пользователей по количеству заказов
        self.user_profile['order_segment'] = ''

        self.user_profile.loc[
            self.user_profile['total_orders'] == 1,
            'order_segment'
        ] = '1 заказ'

        self.user_profile.loc[
            self.user_profile['total_orders'] == 2,
            'order_segment'
        ] = '2 заказа'

        self.user_profile.loc[
            self.user_profile['total_orders'].between(3, 4),
            'order_segment'
        ] = '3–4 заказа'

        self.user_profile.loc[
            self.user_profile['total_orders'] >= 5,
            'order_segment'
        ] = '5 и более заказов'

        # Исключаем идентификатор и признаки, рассчитанные на основе количества заказов
        profile_segments = self.user_profile.drop(
            columns=['user_id', 'total_orders', 'is_two']
        )

        # Рассчитываем корреляцию для сегментов
        self.correlation_segments = profile_segments.phik_matrix(
            interval_cols=[
                'avg_revenue_rub',
                'avg_days_between_orders'
            ]
        )

        return self.correlation_matrix, self.correlation_segments