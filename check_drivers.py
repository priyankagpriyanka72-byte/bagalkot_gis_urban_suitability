try:
    import playwright
    print("PLAYWRIGHT AVAILABLE")
except ImportError:
    print("PLAYWRIGHT NOT AVAILABLE")

try:
    import selenium
    print("SELENIUM AVAILABLE")
except ImportError:
    print("SELENIUM NOT AVAILABLE")
