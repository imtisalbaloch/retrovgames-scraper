from flask import Flask, request, jsonify
from playwright.sync_api import sync_playwright
import requests

# Initialize the Flask app
app = Flask(__name__)

# The main endpoint that Google Apps Script will call
@app.route('/api/index', methods=['POST'])
def scrape_prices():
    # Get the list of URLs sent from Google Sheets
    payload = request.get_json()
    urls_to_scrape = payload.get('urls', [])
    
    if not urls_to_scrape:
        return jsonify({'error': 'No URLs provided'}), 400

    results = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()

        for url in urls_to_scrape:
            try:
                page.goto(url, timeout=20000)
                price = 0.0
                stock = "Error"

                # --- Site-Specific Scraping Logic ---

                # Scraper for DKOldies.com
                if "dkoldies.com" in url:
                    sold_out_element = page.locator(".payment-buttons--sold-out").count()
                    if sold_out_element > 0:
                        stock = "Out of Stock"
                        # Try to find price even if sold out
                        price_text = page.locator(".price--main .price-item--regular").first.inner_text()
                    else:
                        stock = "In Stock"
                        price_text = page.locator(".price--main .price-item--regular").first.inner_text()
                    
                    price_str = price_text.replace('$', '').replace(',', '').strip()
                    price = float(price_str)

                # Scraper for LukieGames.com
                elif "lukiegames.com" in url:
                    out_of_stock_element = page.locator(".product-out-of-stock").count()
                    if out_of_stock_element > 0:
                        stock = "Out of Stock"
                        # LukieGames often removes price when OOS, so we default to 0
                        price = 0.0
                    else:
                        stock = "In Stock"
                        price_text = page.locator("span.product-price").first.inner_text()
                        price_str = price_text.replace('$', '').replace(',', '').strip()
                        price = float(price_str)
                
                # --- Currency Conversion (Future-Proofing) ---
                # This part is ready for when you add non-USD sites
                # For now, it will just confirm the price is in USD
                final_price_usd = price 
                # Example: if price_text contained '£', you would add conversion logic here
                # using the 'requests' library to call a currency API.
                
                results.append({'url': url, 'price_usd': final_price_usd, 'stock': stock})

            except Exception as e:
                # If any error occurs during scraping for a URL, record it
                results.append({'url': url, 'price_usd': 0.0, 'stock': 'Error'})
        
        browser.close()
        
    # Return all the scraped data in a JSON format
    return jsonify({'data': results})

# This allows the app to be run by Vercel
if __name__ == "__main__":
    app.run()