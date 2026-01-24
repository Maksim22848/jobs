import telebot
import os
import tempfile
import requests
import sqlite3
import re
import hashlib
from datetime import datetime
from telebot import types

bot = telebot.TeleBot('_')
API = '_'
AI_API = '_'

#Функция для хеширования пароля
def hash_password(password):
    salt = "281918_what_doesnt_kill_us_makes_us_stronger_819182"
    hashed = hashlib.sha256((password + salt).encode()).hexdigest()
    return hashed

#БД
def init_database():
    conn = sqlite3.connect('C:/Users/User/Desktop/код/test.db')
    cursor = conn.cursor()
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS test (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        full_name TEXT NOT NULL,
        birth_date TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    conn.commit()
    conn.close()

#Проверка формата даты
def is_valid_date(date_str):
    try:
        datetime.strptime(date_str, '%d.%m.%Y')
        return True
    except ValueError:
        return False

#Узнать курс
def get_currency_rate(currency="USD"):
    response = requests.get("https://www.cbr-xml-daily.ru/daily_json.js", timeout=5)
    data = response.json()
    
    if response.status_code == 200:
        cbr_codes = {
            "USD": "USD", "EUR": "EUR", "GBP": "GBP",
            "JPY": "JPY", "CNY": "CNY", "CHF": "CHF"
        }
        
        code = currency.upper()
        if code in cbr_codes and cbr_codes[code] in data["Valute"]:
            valute = data["Valute"][cbr_codes[code]]
            rate = valute["Value"] / valute["Nominal"]
            return round(rate, 2)
        
#ИИшка
def ask_ai(question):
    try:
        auth_url = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
        
        auth_headers = {
            'Authorization': f'Bearer {AI_API}',
            'RqUID': 'b79de293-ec0c-4abc-9abd-c1d71f6423ac',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        auth_data = {
            'scope': 'GIGACHAT_API_PERS'
        }
        
        auth_response = requests.post(
            auth_url,
            headers=auth_headers,
            data=auth_data,
            verify=False,
            timeout=10
        )
        
        if auth_response.status_code != 200:
            return f"Ошибка авторизации: {auth_response.status_code}"
        
        access_token = auth_response.json().get('access_token')
        
        if not access_token:
            return "Не удалось получить токен доступа"
        
        chat_url = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"
        
        chat_headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        chat_data = {
            "model": "GigaChat",
            "messages": [{"role": "user", "content": question}],
            "temperature": 0.7,
            "max_tokens": 1000
        }
        
        chat_response = requests.post(
            chat_url,
            headers=chat_headers,
            json=chat_data,
            verify=False,
            timeout=30
        )
        
        if chat_response.status_code == 200:
            result = chat_response.json()
            return result['choices'][0]['message']['content']
        else:
            return f"Ошибка API: {chat_response.status_code}"
            
    except Exception as e:
        return f"Ошибка: {str(e)}"

#Состояния пользователей
user_states = {}

#Инициализация БД при старте
init_database()

#Кнопки
@bot.message_handler(commands=['start'])
def main(message):
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn1 = types.InlineKeyboardButton('Создать файл', callback_data='create_file')
    btn2 = types.InlineKeyboardButton('Узнать погоду', callback_data='weather')
    btn3 = types.InlineKeyboardButton('Калькулятор', callback_data='calculator')
    btn4 = types.InlineKeyboardButton('Курс валют', callback_data='currency')
    btn5 = types.InlineKeyboardButton('Спросить ИИ', callback_data='ask_ai')
    btn6 = types.InlineKeyboardButton('База данных', callback_data='database')
    markup.add(btn1, btn2, btn3, btn4, btn5, btn6)
    
    bot.send_message(
        message.chat.id,
        f'Привет {message.from_user.first_name}!\nВыберите действие:',
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    chat_id = call.message.chat.id
    
    if call.data == 'create_file':
        user_states[chat_id] = 'waiting_for_text'
        bot.edit_message_text(
            chat_id=chat_id,
            message_id=call.message.message_id,
            text='Отправьте мне текст для создания файла:'
        )
    
    elif call.data == 'weather':
        user_states[chat_id] = 'waiting_for_city'
        bot.edit_message_text(
            chat_id=chat_id,
            message_id=call.message.message_id,
            text='Напишите название города чтобы узнать погоду:'
        )

    elif call.data == 'calculator':
        user_states[chat_id] = 'waiting_for_calculator'
        bot.edit_message_text(
            chat_id=chat_id,
            message_id=call.message.message_id,
            text='Напишите формулу:'
        )
    
    elif call.data == 'ask_ai':
        user_states[chat_id] = 'waiting_for_ai_question'
        bot.edit_message_text(
            chat_id=chat_id,
            message_id=call.message.message_id,
            text='Задайте вопрос ИИ:'
        )
    
#БД
    elif call.data == 'database':
        user_states[chat_id] = None
        markup = types.InlineKeyboardMarkup(row_width=2)
        btn1 = types.InlineKeyboardButton('Добавить запись', callback_data='add_record')
        btn2 = types.InlineKeyboardButton('Найти запись', callback_data='find_record')
        btn3 = types.InlineKeyboardButton('Назад', callback_data='back_to_main')
        markup.add(btn1, btn2, btn3)
        
        bot.edit_message_text(
            chat_id=chat_id,
            message_id=call.message.message_id,
            text='База данных пользователей:\n\nФормат добавления:\nФИО ДД.ММ.ГГГГ пароль\n\nФормат поиска:\nнайти: значение\n\nПример добавления:\nИванов Иван Иванович 15.05.1990 mypassword123\n\nПример поиска:\nнайти: Иванов\nнайти: mypassword123\nнайти: 15.05.1990',
            reply_markup=markup
        )
    
    elif call.data == 'add_record':
        user_states[chat_id] = 'waiting_for_db_add'
        bot.edit_message_text(
            chat_id=chat_id,
            message_id=call.message.message_id,
            text='Введите данные в формате:\nФИО ДД.ММ.ГГГГ пароль\n\nПример: Иванов Иван Иванович 15.05.1990 mypassword123'
        )
    
    elif call.data == 'find_record':
        user_states[chat_id] = 'waiting_for_db_find'
        bot.edit_message_text(
            chat_id=chat_id,
            message_id=call.message.message_id,
            text='Введите поисковый запрос в формате:\nнайти: значение\n\nПример:\nнайти: Иванов\nнайти: mypassword123\nнайти: 15.05.1990'
        )
    
    elif call.data == 'back_to_main':
        user_states[chat_id] = None
        markup = types.InlineKeyboardMarkup(row_width=2)
        btn1 = types.InlineKeyboardButton('Создать файл', callback_data='create_file')
        btn2 = types.InlineKeyboardButton('Узнать погоду', callback_data='weather')
        btn3 = types.InlineKeyboardButton('Калькулятор', callback_data='calculator')
        btn4 = types.InlineKeyboardButton('Курс валют', callback_data='currency')
        btn5 = types.InlineKeyboardButton('Спросить ИИ', callback_data='ask_ai')
        btn6 = types.InlineKeyboardButton('База данных', callback_data='database')
        markup.add(btn1, btn2, btn3, btn4, btn5, btn6)
        
        bot.edit_message_text(
            chat_id=chat_id,
            message_id=call.message.message_id,
            text=f'Привет {call.from_user.first_name}!\nВыберите действие:',
            reply_markup=markup
        )
    
#Курс валют
    elif call.data == 'currency':
        user_states[chat_id] = None
        
        usd = get_currency_rate("USD")
        eur = get_currency_rate("EUR")
        gbp = get_currency_rate("GBP")
        jpy = get_currency_rate("JPY")
        
        text = (
            f"Курс валют к рублю:\n\n"
            f"Доллар (USD): {usd} руб.\n"
            f"Евро (EUR): {eur} руб.\n"
            f"Фунт (GBP): {gbp} руб.\n"
            f"Йена (JPY): {jpy} руб. \n\n"
        )
#Возврат кнопок
        markup = types.InlineKeyboardMarkup(row_width=2)
        btn1 = types.InlineKeyboardButton('Создать файл', callback_data='create_file')
        btn2 = types.InlineKeyboardButton('Узнать погоду', callback_data='weather')
        btn3 = types.InlineKeyboardButton('Калькулятор', callback_data='calculator')
        btn4 = types.InlineKeyboardButton('Курс валют', callback_data='currency')
        btn5 = types.InlineKeyboardButton('Спросить ИИ', callback_data='ask_ai')
        btn6 = types.InlineKeyboardButton('База данных', callback_data='database')
        markup.add(btn1, btn2, btn3, btn4, btn5, btn6)
        
        bot.edit_message_text(
            chat_id=chat_id,
            message_id=call.message.message_id,
            text=text,
            reply_markup=markup
        )

#Добавление записи в БД
def add_user_record(user_id, data_str):
    try:
        parts = data_str.split()
        if len(parts) < 3:
            return "Ошибка: Недостаточно данных. Формат: ФИО ДД.ММ.ГГГГ пароль"
        
        date_pattern = r'\d{2}\.\d{2}\.\d{4}'
        date_match = None
        date_index = -1
        
        for i, part in enumerate(parts):
            if re.match(date_pattern, part):
                date_match = part
                date_index = i
                break

        if not is_valid_date(date_match) or not date_match:
            return "Ошибка: Неверный формат даты. Используйте ДД.ММ.ГГГГ"
        
        full_name = ' '.join(parts[:date_index])
        password = ' '.join(parts[date_index + 1:])
        
        if not full_name or not password:
            return "Ошибка: Не указаны ФИО или пароль"
        
#Хешируем пароль
        password_hash = hash_password(password)
        
        conn = sqlite3.connect('C:/Users/User/Desktop/код/test.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO test (user_id, full_name, birth_date, password_hash)
            VALUES (?, ?, ?, ?)
        ''', (user_id, full_name, date_match, password_hash))
        
        conn.commit()
        conn.close()
        
        return f"Запись добавлена:\nФИО: {full_name}\nДата рождения: {date_match}\nПароль: [защищен]"
    
    except Exception as e:
        return f"Ошибка при добавлении записи: {str(e)}"

#Поиск записи в БД
def find_user_record(user_id, search_value):
    try:
        conn = sqlite3.connect('C:/Users/User/Desktop/код/test.db')
        cursor = conn.cursor()
        
#Поиск по полям
        cursor.execute('''
            SELECT full_name, birth_date FROM test 
            WHERE user_id = ? AND 
                  (full_name LIKE ? OR 
                   birth_date LIKE ?)
        ''', (user_id, 
              f'%{search_value}%', 
              f'%{search_value}%'))
        
        records = cursor.fetchall()
        conn.close()
        
        if records:
            text = "Найденные записи:\n\n"
            for i, record in enumerate(records, 1):
                text += f"{i}. ФИО: {record[0]}\n   Дата: {record[1]}\n\n"
            return text
        else:

            conn = sqlite3.connect('C:/Users/User/Desktop/код/test.db')
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT full_name, birth_date FROM test 
                WHERE user_id = ? AND 
                      (full_name LIKE ? OR birth_date LIKE ?)
            ''', (user_id, f'%{search_value}%', f'%{search_value}%'))
            
            records = cursor.fetchall()
            conn.close()
            
            if records:
                text = "Найденные записи:\n\n"
                for i, record in enumerate(records, 1):
                    text += f"{i}. ФИО: {record[0]}\n   Дата: {record[1]}\n\n"
                return text
            else:
                return "Записей по вашему запросу не найдено."
    
    except Exception as e:
        return f"Ошибка при поиске: {str(e)}"

#Текст в файл
@bot.message_handler(content_types=['text'])
def handle_all_text(message):
    chat_id = message.chat.id

    text = message.text.strip()

#Обработка добавления записи в БД
    if user_states.get(chat_id) == 'waiting_for_db_add':
        user_states[chat_id] = None
        result = add_user_record(chat_id, text)
        
        markup = types.InlineKeyboardMarkup(row_width=2)
        btn1 = types.InlineKeyboardButton('Добавить еще', callback_data='add_record')
        btn2 = types.InlineKeyboardButton('Найти запись', callback_data='find_record')
        btn3 = types.InlineKeyboardButton('Назад', callback_data='database')
        markup.add(btn1, btn2, btn3)
        
        bot.send_message(chat_id, result, reply_markup=markup)
        return
    
#Обработка поиска записи в БД
    elif user_states.get(chat_id) == 'waiting_for_db_find':
        user_states[chat_id] = None
        
        if text.lower().startswith('найти:'):
            search_value = text[6:].strip()
            if search_value:
                result = find_user_record(chat_id, search_value)
            else:
                result = "Введите значение для поиска после 'найти:'"
        else:
            result = "Используйте формат: найти: значение"
        
        markup = types.InlineKeyboardMarkup(row_width=2)
        btn1 = types.InlineKeyboardButton('Добавить запись', callback_data='add_record')
        btn2 = types.InlineKeyboardButton('Найти еще', callback_data='find_record')
        btn3 = types.InlineKeyboardButton('Назад', callback_data='database')
        markup.add(btn1, btn2, btn3)
        
        bot.send_message(chat_id, result, reply_markup=markup)
        return
    
#Поиск без меню
    elif text.lower().startswith('найти:'):
        search_value = text[6:].strip()
        if search_value:
            result = find_user_record(chat_id, search_value)
        else:
            result = "Введите значение для поиска после 'найти:'"
        
        markup = types.InlineKeyboardMarkup(row_width=2)
        btn1 = types.InlineKeyboardButton('Добавить запись', callback_data='add_record')
        btn2 = types.InlineKeyboardButton('Найти еще', callback_data='find_record')
        btn3 = types.InlineKeyboardButton('Назад', callback_data='database')
        markup.add(btn1, btn2, btn3)
        
        bot.send_message(chat_id, result, reply_markup=markup)
        return
    
    
    if user_states.get(chat_id) == 'waiting_for_text':
        user_states[chat_id] = None
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(message.text)
            tmp_file = f.name
        
        try:
            with open(tmp_file, 'rb') as file:
                bot.send_document(
                    chat_id=chat_id,
                    document=file,
                    visible_file_name=f"текст_{message.from_user.first_name}.txt",
                    caption="Готово!"
                )
        
        finally:
            if os.path.exists(tmp_file):
                os.unlink(tmp_file)
#Возврат кнопок
        markup = types.InlineKeyboardMarkup(row_width=2)
        btn1 = types.InlineKeyboardButton('Создать файл', callback_data='create_file')
        btn2 = types.InlineKeyboardButton('Узнать погоду', callback_data='weather')
        btn3 = types.InlineKeyboardButton('Калькулятор', callback_data='calculator')
        btn4 = types.InlineKeyboardButton('Курс валют', callback_data='currency')
        btn5 = types.InlineKeyboardButton('Спросить ИИ', callback_data='ask_ai')
        btn6 = types.InlineKeyboardButton('База данных', callback_data='database')
        markup.add(btn1, btn2, btn3, btn4, btn5, btn6)
        
        bot.send_message(
            chat_id,
            'Что делаем дальше?',
            reply_markup=markup
        )
    
#Погода в городе
    elif user_states.get(chat_id) == 'waiting_for_city':
        user_states[chat_id] = None
        
        city = message.text.strip()
        
        try:
            res = requests.get(f'https://api.openweathermap.org/data/2.5/weather?q={city}&appid={API}&units=metric')
            data = res.json()
            
            if res.status_code == 200:
                temp = data["main"]["temp"]
                bot.reply_to(message, f'{city}: {temp}°C')
            else:
                error_msg = data.get('message', 'Неизвестная ошибка')
                bot.reply_to(message, f'Ошибка: {error_msg}')
        
        except Exception as e:
            bot.reply_to(message, f'Ошибка при получении погоды: {str(e)}')
#Возврат кнопок
        markup = types.InlineKeyboardMarkup(row_width=2)
        btn1 = types.InlineKeyboardButton('Создать файл', callback_data='create_file')
        btn2 = types.InlineKeyboardButton('Узнать погоду', callback_data='weather')
        btn3 = types.InlineKeyboardButton('Калькулятор', callback_data='calculator')
        btn4 = types.InlineKeyboardButton('Курс валют', callback_data='currency')
        btn5 = types.InlineKeyboardButton('Спросить ИИ', callback_data='ask_ai')
        btn6 = types.InlineKeyboardButton('База данных', callback_data='database')
        markup.add(btn1, btn2, btn3, btn4, btn5, btn6)
        
        bot.send_message(
            chat_id,
            'Что делаем дальше?',
            reply_markup=markup
        )

#Калькулятор
    elif user_states.get(chat_id) == 'waiting_for_calculator':
        user_states[chat_id] = None

        expr = message.text
        expr = expr.replace('×', '*').replace('÷', '/').replace('^', '**')
    
        try:
            result = eval(expr, {"__builtins__": {}})
        
            bot.reply_to(message, f"{expr} = {result}")
        
        except:
            bot.reply_to(message, "Ошибка в формуле")
#Возврат кнопок
        markup = types.InlineKeyboardMarkup(row_width=2)
        btn1 = types.InlineKeyboardButton('Создать файл', callback_data='create_file')
        btn2 = types.InlineKeyboardButton('Узнать погоду', callback_data='weather')
        btn3 = types.InlineKeyboardButton('Калькулятор', callback_data='calculator')
        btn4 = types.InlineKeyboardButton('Курс валют', callback_data='currency')
        btn5 = types.InlineKeyboardButton('Спросить ИИ', callback_data='ask_ai')
        btn6 = types.InlineKeyboardButton('База данных', callback_data='database')
        markup.add(btn1, btn2, btn3, btn4, btn5, btn6)
        
        bot.send_message(
            chat_id,
            'Что делаем дальше?',
            reply_markup=markup
        )

#Вопрос ИИ
    elif user_states.get(chat_id) == 'waiting_for_ai_question':
        user_states[chat_id] = None
        
        bot.send_chat_action(chat_id, 'typing')
        
        answer = ask_ai(message.text)
        
        bot.reply_to(message, f"ИИ отвечает:\n\n{answer}")
#Возврат кнопок
        markup = types.InlineKeyboardMarkup(row_width=2)
        btn1 = types.InlineKeyboardButton('Создать файл', callback_data='create_file')
        btn2 = types.InlineKeyboardButton('Узнать погоду', callback_data='weather')
        btn3 = types.InlineKeyboardButton('Калькулятор', callback_data='calculator')
        btn4 = types.InlineKeyboardButton('Курс валют', callback_data='currency')
        btn5 = types.InlineKeyboardButton('Спросить ИИ', callback_data='ask_ai')
        btn6 = types.InlineKeyboardButton('База данных', callback_data='database')
        markup.add(btn1, btn2, btn3, btn4, btn5, btn6)
        
        bot.send_message(chat_id, 'Что делаем дальше?', reply_markup=markup)

bot.polling(none_stop=True)