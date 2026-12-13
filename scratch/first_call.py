import requests

url = "https://api.coingecko.com/api/v3/coins/markets"
params = {"vs_currency": "usd",
          "orders": "market_cap_desc", 
          "per_page":10,
          "page":2
          }
response = requests.get(url,params=params,timeout=30)
print("Status:",response.status_code)

coins = response.json()
print("Records:",len(coins))

for coin in coins:
    print(f"{coin['market_cap_rank']:>3} {coin['symbol'].upper():<6}${coin['current_price']:,.2f}")