import asyncio
import aiohttp
import os
from dotenv import load_dotenv


load_dotenv()
EXCHANGE_KEY = os.getenv("EXCHANGERATE_API_KEY")


CURRENCY_MAP = {
    "американский доллар": "USD",
    "доллар": "USD",
    "евро": "EUR",
    "украинская гривна": "UAH",
    "гривна": "UAH",
    "польский злотый": "PLN",
    "злотый": "PLN",
    "британский фунт": "GBP",
    "фунт": "GBP",
    "японская иена": "JPY",
    "иена": "JPY",
    "швейцарский франк": "CHF",
    "франк": "CHF",
    "китайский юань": "CNY",
    "юань": "CNY",
    "канадский доллар": "CAD",
    "австралийский доллар": "AUD",
    "молдавский лей": "MDL",  
    "лей": "MDL",             
    "турецкая лира": "TRY",   
    "лира": "TRY"
}


async def nbg_rate(session, base, target, quantity, rates):
    try:
        # Официальный API Национального Банка Грузии
        url = "https://nbg.gov.ge/gw/api/ct/monetarypolicy/currencies/en/json"
        async with session.get(url) as response:
            data = await response.json()
            # Данные лежат в первом элементе списка
            currencies = data[0]['currencies']
            # Находим цену базовой и целевой валюты в Лари (GEL)
            # Если валюта GEL, цена = 1. Если нет - ищем в списке.
            base_val = 1 if base == "GEL" else next(c['rate'] / c['quantity'] for c in currencies if c['code'] == base)
            target_val = 1 if target == "GEL" else next(c['rate'] / c['quantity'] for c in currencies if c['code'] == target)
            # Рассчитываем курс
            rate = base_val / target_val
            result = quantity * rate
            rates.append((rate,  result,"Грузия (NBG)"))
            print(f"Банк Грузии: за {quantity} {base} вы получите {result:.2f} {target}")
    except Exception as e:
        print(f"Ошибка NBG: {e}")


async def exchange_rate(session, base, target, quantity, rates):
    try:
        url = f"https://v6.exchangerate-api.com/v6/{EXCHANGE_KEY}/latest/{base}"
        async with session.get(url) as response:
            data = await response.json()
            if target in data['conversion_rates']:
                rate = data['conversion_rates'][target]
                result = quantity * rate
                rates.append((rate, result, "ExchangeRate"))
                print(f"ExchangeRate: за {quantity} {base} вы получите {result:.2f} {target}")
            else:
                print(f"ExchangeRate: Не нашел одну из валют ({base} или {target})")
    except Exception as e:
        print(f"Ошибка ExchangeRate: {e}")


async def nbu_rate(session, base, target, quantity, rates):
    try:
        url = "https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?json"
        async with session.get(url) as response:
            data = await response.json()
            # Логика для гривны, так как её нет в списке НБУ 
            base_in_uah = 1 if base == "UAH" else next((item['rate'] for item in data if item['cc'] == base), None)
            target_in_uah = 1 if target == "UAH" else next((item['rate'] for item in data if item['cc'] == target), None)
            if base_in_uah and target_in_uah:
                # формула кросс-курса через гривну
                cross_rate = base_in_uah / target_in_uah
                result = quantity * cross_rate
                rates.append((cross_rate, result, "Украинский банк (НБУ)"))
                print(f"Украинский банк: за {quantity} {base} вы получите {result:.2f} {target}")
            else:
                print(f"НБУ: Не нашел одну из валют ({base} или {target})")
    except Exception as e:
        print(f"Ошибка НБУ: {e}")


async def nbp_rate(session, base, target, quantity, rates):
    try:
        # Получаем данные только из таблицы А (основные мировые валюты)
        url = "https://api.nbp.pl/api/exchangerates/tables/a/?format=json"
        async with session.get(url) as response:
            data = await response.json()
            rates_list = data[0]['rates']
            # Ищем курсы к польскому злотому (PLN)
            # Если валюта PLN, то её курс равен 1
            base_in_pln = 1 if base == "PLN" else next((item['mid'] for item in rates_list if item['code'] == base), None)
            target_in_pln = 1 if target == "PLN" else next((item['mid'] for item in rates_list if item['code'] == target), None)
            if base_in_pln and target_in_pln:
                # Формула кросс-курса через PLN:
                cross_rate = base_in_pln / target_in_pln
                result = quantity * cross_rate
                rates.append((cross_rate, result, "Польский банк (NBP)"))
                print(f"Польский банк: за {quantity} {base} вы получите {result:.2f} {target}")
            else:
                print(f"NBP: Не нашел одну из валют ({base} или {target})")
    except Exception as e:
        print(f"Ошибка NBP: {e}")


async def coingecko_rate(session, base, target, quantity, rates):
    try:
        # CoinGecko требует названия в нижнем регистре (usd, eur)
        base_low = base.lower()
        target_low = target.lower()
        url = "https://api.coingecko.com/api/v3/exchange_rates"
        async with session.get(url) as response:
            data = await response.json()
            rates_data = data['rates']
            # Проверяем наличие валют (например, 'usd' и 'eur')
            if base_low in rates_data and target_low in rates_data:
                # Получаем цену Биткоина в этих валютах
                base_val = rates_data[base_low]['value']   # Сколько base за 1 BTC
                target_val = rates_data[target_low]['value'] # Сколько target за 1 BTC
                # Формула кросс-курса через BTC:
                # (Target за BTC) / (Base за BTC)
                cross_rate = target_val / base_val
                result = quantity * cross_rate
                rates.append((cross_rate, result, "CoinGecko (через BTC)"))
                print(f"CoinGecko: за {quantity} {base} вы получите {result:.2f} {target}")
            else:
                print("CoinGecko: Валюта не поддерживается")
    except Exception as e:
        print(f"Ошибка CoinGecko: {e}")


async def main():
    rates = []
    print("Доступные валюты:  Американский доллар, Евро, Гривна, Злотый, Британский фунт, Иена, Франк, Юань, Канадский доллар, Австралийский доллар")
    base_currency = input("Введите валюту, которую меняем: ").strip().lower()
    target_currency = input("Введите валюту, на которую меняем: ").strip().lower()
    quantity_raw = input("Введите количество валюты которую меняем: ").replace(",", ".")
    try:
        quantity = float(quantity_raw)
    except ValueError:
        print("Ошибка: количество должно быть числом.")
        return 
    # Проверка: если ввели неправильное название
    base_code = CURRENCY_MAP.get(base_currency)
    target_code = CURRENCY_MAP.get(target_currency)
    if not base_code or not target_code:
        print("Ошибка: вы написали неправильное название валюты.")
        return
    if base_currency == target_currency:
        print("-" * 50)
        print(f"Курс {base_currency}/{target_currency}: 1.0000")
        print("-" * 40)
        return 
    print(f"\nПоиск...\n")
    connector = aiohttp.TCPConnector(ssl=False)
    async with aiohttp.ClientSession(connector=connector) as session:
        try:
            async with asyncio.TaskGroup() as tg:
                tg.create_task(nbg_rate(session, base_code, target_code, quantity, rates))
                tg.create_task(exchange_rate(session, base_code, target_code, quantity, rates))
                tg.create_task(nbu_rate(session, base_code, target_code, quantity, rates))
                tg.create_task(coingecko_rate(session, base_code, target_code, quantity, rates))
                tg.create_task(nbp_rate(session, base_code, target_code, quantity, rates))
        except ExceptionGroup as eg:
            # Если несколько задач упадут, ExceptionGroup соберет все ошибки
            print(f"Произошли ошибки при выполнении запросов: {eg}")
    if rates:
        best_buy_val, best_buy_total, best_buy_name = min(rates)
        best_sell_val, best_sell_total, best_sell_name = max(rates)
        print("-" * 50)
        print(f"ИТОГ ДЛЯ {quantity} {base_code}:")
        # Используем MAX (best_sell), потому что это лучший результат для текущего обмена
        print(f"Лучший для обмена {base_code} на {target_code}. [{best_sell_name}] Курс: {best_sell_val:.4f} -> Вы получите {best_sell_total:.2f} {target_code}")
        # Используем min (best_buy), потому что чем ниже курс, тем дешевле обойдется покупка базовой валюты за целевую
        print(f"Лучший для обмена {target_code} на {base_code}: [{best_buy_name}] "f"Курс: {best_buy_val:.4f} -> В этом банке покупка {base_code} обойдется дешевле всего")    
    else:
        print("Не удалось получить данные.")


if __name__ == "__main__":
    asyncio.run(main())
