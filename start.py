import telebot
import os
import tempfile
import requests
from telebot import types

bot = telebot.TeleBot('_')
API = '_'
AI_API = '_'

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

user_states = {}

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

#Кнопки
@bot.message_handler(commands=['start'])
def main(message):
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn1 = types.InlineKeyboardButton('Создать файл', callback_data='create_file')
    btn2 = types.InlineKeyboardButton('Узнать погоду', callback_data='weather')
    btn3 = types.InlineKeyboardButton('Калькулятор', callback_data='calculator')
    btn4 = types.InlineKeyboardButton('Курс валют', callback_data='currency')
    btn5 = types.InlineKeyboardButton('Спросить ИИ', callback_data='ask_ai')
    markup.add(btn1, btn2, btn3, btn4, btn5)
    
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
        markup.add(btn1, btn2, btn3, btn4, btn5)
        
        bot.edit_message_text(
            chat_id=chat_id,
            message_id=call.message.message_id,
            text=text,
            reply_markup=markup
        )

#Текст в файл
@bot.message_handler(content_types=['text'])
def handle_all_text(message):
    chat_id = message.chat.id
    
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
        markup.add(btn1, btn2, btn3, btn4, btn5)
        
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
        markup.add(btn1, btn2, btn3, btn4, btn5)
        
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
        markup.add(btn1, btn2, btn3, btn4, btn5)
        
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
        markup.add(btn1, btn2, btn3, btn4, btn5)
        
        bot.send_message(chat_id, 'Что делаем дальше?', reply_markup=markup)


bot.polling(none_stop=True)
