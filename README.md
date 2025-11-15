# Boardline Number Classifier

A Python application that classifies phone numbers as "boardline numbers" (company main/receptionist numbers) or direct contact numbers. This tool is designed for B2B marketing teams to filter out main company switchboard numbers from lead lists.

## What is a Boardline Number?

A boardline number is a company's main phone number, typically answered by a receptionist or automated system, which then transfers calls to extensions. These numbers are usually:
- Listed on the company's "Contact Us" page
- Found in Google search results for the company
- Not useful for direct outreach to specific leads

## How It Works

The classifier determines if a phone number is a boardline number by:

1. **Website Scraping**: Checks the company's website (Contact Us, About, Support pages) for phone numbers
2. **Google Search**: Searches for the company's official phone number on Google
3. **Number Matching**: Compares the input phone number against all found numbers
4. **Classification**: If the number matches a publicly listed number, it's classified as a boardline number

## Features

- ✅ Batch processing from CSV files
- ✅ Intelligent phone number normalization and matching
- ✅ Multi-source verification (website + Google search)
- ✅ Confidence scoring (high/medium/low)
- ✅ Detailed reasoning for each classification
- ✅ Comprehensive logging
- ✅ Rate limiting and retry logic
- ✅ Error handling

## Installation

### Prerequisites

- Python 3.7 or higher
- pip

### Setup

1. Clone this repository:
```bash
git clone https://github.com/praveenkkarnam/BoardlineNumbers.git
cd BoardlineNumbers
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Input Format

Create a CSV file with the following columns:
- `phone_number`: The phone number to classify
- `company_domain`: The company's website domain

Example `input.csv`:
```csv
phone_number,company_domain
408-536-6000,adobe.com
555-123-4567,example.com
+1-650-253-0000,google.com
```

### Running the Classifier

Basic usage:
```bash
python boardline_classifier.py input.csv output.csv
```

With verbose logging:
```bash
python boardline_classifier.py input.csv output.csv --verbose
```

### Output Format

The output CSV will contain:
- `phone_number`: Original phone number
- `company_domain`: Original company domain
- `is_boardline`: Boolean (True/False) indicating if it's a boardline number
- `confidence`: Classification confidence (high/medium/low)
- `found_on_website`: Whether the number was found on the company website
- `found_on_google`: Whether the number was found via Google search
- `matching_numbers`: List of matching numbers found
- `reasoning`: Explanation of the classification

Example `output.csv`:
```csv
phone_number,company_domain,is_boardline,confidence,found_on_website,found_on_google,matching_numbers,reasoning
408-536-6000,adobe.com,True,high,True,True,408-536-6000; (408) 536-6000,Number found on both company website and Google search
555-123-4567,example.com,False,medium,False,False,,Number not found on company website or Google search
```

## How Phone Number Matching Works

The classifier uses intelligent normalization to match phone numbers:

1. **Normalization**: Removes all formatting (spaces, dashes, parentheses)
2. **Country Code Handling**: Handles +1 and 1 prefixes for US numbers
3. **Comparison**: Compares the last 10 digits for US numbers
4. **Fuzzy Matching**: Accounts for different formatting styles

Examples of matching numbers:
- `408-536-6000` matches `(408) 536-6000`
- `+1-408-536-6000` matches `4085366000`
- `1-408-536-6000` matches `408.536.6000`

## Confidence Levels

- **High**: Number found on both company website AND Google search
- **Medium**: Number found on company website OR Google search (but not both)
- **Low**: Uncertain match or insufficient data

## Limitations & Considerations

1. **Rate Limiting**: The tool includes delays between requests to be respectful to servers
2. **Google Search**: Basic HTML scraping; for production use, consider Google Custom Search API
3. **Website Changes**: Results depend on current website content
4. **False Positives**: Some direct numbers might be listed on websites
5. **False Negatives**: Not all boardline numbers are publicly listed

## Improving Accuracy

For better results:
- Ensure company domains are correct and active
- Use complete phone numbers with area codes
- Consider using premium APIs (Google Custom Search API, SerpAPI) for more reliable Google search
- Manually verify high-value leads

## Future Enhancements

- [ ] Integration with Google Custom Search API
- [ ] Support for international phone number formats
- [ ] Machine learning-based classification
- [ ] API endpoint for real-time classification
- [ ] Database caching of known boardline numbers
- [ ] Integration with CRM systems

## Troubleshooting

**No numbers found:**
- Check if the company domain is correct
- Verify the website is accessible
- Try with `--verbose` flag to see detailed logs

**Too many false positives:**
- Review the `reasoning` column in output
- Consider filtering by `confidence` level
- Manually review `medium` confidence results

**Slow processing:**
- Normal for large batches (includes rate limiting)
- Consider processing in smaller batches
- Check network connectivity

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

MIT License

## Contact

For questions or issues, please open an issue on GitHub.

## Acknowledgments

Built for B2B marketing teams to improve lead quality and sales efficiency.
