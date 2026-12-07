# Импортируем класс для обработки и анализа данных
from src.processing import DataProcessor


# Запускаем основные этапы проекта
def main():
    # Создаём экземпляр класса
    processor = DataProcessor()

    # Загружаем основные данные и курсы валют
    processor.load_data('data/purchases.csv')
    processor.load_currency_data('data/final_tickets_tenge_df.csv')

    # Очищаем и обрабатываем данные
    processor.preprocess_data()

    # Создаём профили пользователей
    user_profile = processor.create_user_profile()

    # Рассчитываем Retention по сегментам
    processor.retention_by_segments()

    # Проверяем продуктовые гипотезы
    processor.hypothesis_testing()

    # Проводим корреляционный анализ
    processor.correlation_analysis()

    # Выводим итоговый отчёт
    print('\nОТЧЁТ ПО ИССЛЕДОВАНИЮ ЯНДЕКС АФИШИ')
    print('-' * 45)

    print(f'Количество заказов после обработки: {len(processor.df)}')
    print(f'Количество пользователей в профиле: {len(user_profile)}')

    print('\nОсновные выводы:')

    print(
        '1. Выше среднего возвращаются пользователи, '
        'начавшие с выставок, театра и концертов, '
        'а также пользователи, оформившие первый заказ через desktop.'
    )

    print(
        '2. Пользователи, начавшие со спортивных мероприятий, '
        'возвращаются реже пользователей, начавших с концертов: '
        '55.79% против 61.82%.'
    )

    print(
        '3. Различия между сегментами показывают связь '
        'характеристик первого заказа с повторными покупками, '
        'но не доказывают причинное влияние.'
    )


# Запускаем программу
if __name__ == '__main__':
    main()