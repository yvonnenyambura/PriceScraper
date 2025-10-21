import requests
from bs4 import BeautifulSoup
import pandas as pd
from tabulate import tabulate
from datetime import datetime
from colorama import Fore, Style
import plotly.graph_objects as go
import webbrowser
import os

currency_from = 'GBP'
currency_to = input("Enter the target currency code (e.g., KES, USD): ").upper()

# API
API_KEY = "bdc9dfd4c53b831e24350990" 
url = f"https://v6.exchangerate-api.com/v6/{API_KEY}/latest/{currency_from}"

try:
    response = requests.get(url)
    response.raise_for_status()
    data = response.json()
    if data['result'] != 'success':
        print(Fore.RED + "Error fetching exchange rates." + Style.RESET_ALL)
        exit()
    conversion_rate = data['conversion_rates'].get(currency_to)
    if conversion_rate is None:
        print(Fore.RED + f"Currency {currency_to} not supported." + Style.RESET_ALL)
        exit()
    print(Fore.GREEN + f"1 {currency_from} = {conversion_rate} {currency_to}" + Style.RESET_ALL)
except requests.exceptions.RequestException as e:
    print(Fore.RED + f"Error fetching exchange rates: {e}" + Style.RESET_ALL)
    exit()

# Scraping
url = "https://books.toscrape.com/catalogue/category/books_1/index.html"

try:
    response = requests.get(url)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'html.parser')
    products = []
    for book in soup.select('article.product_pod')[:10]:
        name = book.h3.a['title']
        price_text = book.find('p', class_='price_color').text
        price = float(price_text.replace('£', '').replace('Â', ''))
        products.append({'name': name, 'price_gbp': price})
except requests.exceptions.RequestException as e:
    print(Fore.RED + f"Error fetching product data: {e}" + Style.RESET_ALL)
    exit()

# Conversion of prices
for product in products:
    product[f'price_{currency_to.lower()}'] = round(product['price_gbp'] * conversion_rate, 2)


timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
for product in products:
    product['timestamp'] = timestamp

# csv
df = pd.DataFrame(products)
csv_file = f'books_prices_{currency_to}.csv'
df.to_csv(csv_file, index=False)
print(Fore.CYAN + f"\nData saved to {csv_file}\n" + Style.RESET_ALL)


print(Fore.YELLOW + "=== BOOK PRICES ===" + Style.RESET_ALL)
print(tabulate(df, headers='keys', tablefmt='fancy_grid'))

# Chart
names = [p['name'] for p in products]
original_prices = [p['price_gbp'] for p in products]
converted_prices = [p[f'price_{currency_to.lower()}'] for p in products]

fig = go.Figure()
fig.add_trace(go.Bar(
    y=names,
    x=original_prices,
    name=f'{currency_from} (Original)',
    orientation='h',
    text=None,
    hovertemplate='%{x:.2f} ' + currency_from + '<extra></extra>',
    marker_color='#1f77b4',  
    hoverlabel=dict(
        bgcolor='green',   
        font_size=14,     
        font_color='white' 
    )
))

fig.add_trace(go.Bar(
    y=names,
    x=converted_prices,
    name=f'{currency_to} (Converted)',
    orientation='h',
    text=None,
    hovertemplate='%{x:.2f} ' + currency_to + '<extra></extra>',
    marker_color='#ff7f0e',
    hoverlabel=dict(
        bgcolor="green",   
        font_size=14,
        font_color='white'  
    )
))


fig.update_layout(
    barmode='group',
    title=f'Original ({currency_from}) vs Converted ({currency_to}) Prices',
    xaxis_title='Price',
    yaxis_title='Book Name',
    yaxis=dict(autorange="reversed"),  
    hovermode='closest',
    dragmode='pan',
    template='plotly_white'
)

# chart as HTML
html_file = f'book_prices_{currency_to}.html'
fig.write_html(html_file)
print(Fore.GREEN + f"Interactive chart saved as {html_file}" + Style.RESET_ALL)


full_path = os.path.abspath(html_file)
webbrowser.open(f'file://{full_path}')
