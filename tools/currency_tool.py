from langchain_core.tools import tool

@tool
def convert_currency(amount: float, source_currency: str, target_currency: str) -> str:
    """Converts an amount from one currency to another using a mock exchange rate."""
    # Mocking exchange rates for demonstration purposes
    mock_rates = {
        "USD": 1.0, 
        "EUR": 0.85, 
        "GBP": 0.73, 
        "INR": 83.0, 
        "JPY": 150.0,
        "CAD": 1.35,
        "AUD": 1.53
    }
    
    source_currency = source_currency.upper()
    target_currency = target_currency.upper()
    
    if source_currency not in mock_rates or target_currency not in mock_rates:
        return f"Currency not supported. Supported currencies: {', '.join(mock_rates.keys())}"
        
    usd_amount = amount / mock_rates[source_currency]
    converted_amount = usd_amount * mock_rates[target_currency]
    return f"{amount} {source_currency} is approximately equal to {converted_amount:.2f} {target_currency}"
