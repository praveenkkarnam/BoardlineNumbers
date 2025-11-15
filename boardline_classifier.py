#!/usr/bin/env python3
"""
Boardline Number Classifier
Identifies if a phone number is a company's main/boardline number by checking
company websites and Google search results.
"""

import re
import csv
import logging
import argparse
from typing import List, Dict, Tuple, Optional
from urllib.parse import urljoin, urlparse
import time

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class PhoneNumberNormalizer:
    """Normalize and compare phone numbers"""

    @staticmethod
    def normalize(phone: str) -> str:
        """
        Normalize phone number by removing all non-digit characters
        except the leading + for international numbers
        """
        if not phone:
            return ""

        # Keep only digits and leading +
        cleaned = re.sub(r'[^\d+]', '', phone)

        # Remove + if it's not at the beginning
        if '+' in cleaned:
            cleaned = '+' + cleaned.replace('+', '')

        # Remove leading 1 for US numbers (normalize to 10 digits)
        if cleaned.startswith('1') and len(cleaned) == 11:
            cleaned = cleaned[1:]
        elif cleaned.startswith('+1') and len(cleaned) == 12:
            cleaned = cleaned[2:]

        return cleaned

    @staticmethod
    def extract_phone_numbers(text: str) -> List[str]:
        """Extract phone numbers from text using regex patterns"""
        if not text:
            return []

        # Common phone number patterns
        patterns = [
            r'\+?1?\s*\(?(\d{3})\)?[\s.-]?(\d{3})[\s.-]?(\d{4})',  # US format
            r'\+?\d{1,3}[\s.-]?\(?\d{2,4}\)?[\s.-]?\d{3,4}[\s.-]?\d{3,4}',  # International
        ]

        phone_numbers = []
        for pattern in patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                if isinstance(match, tuple):
                    # Reconstruct from groups
                    phone = ''.join(match)
                else:
                    phone = match
                phone_numbers.append(phone)

        # Also find standalone number patterns
        standalone = re.findall(r'\d{3}[-.\s]?\d{3}[-.\s]?\d{4}', text)
        phone_numbers.extend(standalone)

        return list(set(phone_numbers))  # Remove duplicates

    @staticmethod
    def matches(phone1: str, phone2: str) -> bool:
        """Check if two phone numbers match after normalization"""
        norm1 = PhoneNumberNormalizer.normalize(phone1)
        norm2 = PhoneNumberNormalizer.normalize(phone2)

        if not norm1 or not norm2:
            return False

        # Direct match
        if norm1 == norm2:
            return True

        # Check if one is contained in the other (for partial matches)
        if len(norm1) >= 10 and len(norm2) >= 10:
            return norm1[-10:] == norm2[-10:]  # Compare last 10 digits

        return False


class WebsiteScraper:
    """Scrape company websites for phone numbers"""

    def __init__(self, timeout: int = 10):
        self.timeout = timeout
        self.session = self._create_session()

    def _create_session(self) -> requests.Session:
        """Create a requests session with retry logic"""
        session = requests.Session()
        retry = Retry(
            total=3,
            backoff_factor=0.3,
            status_forcelist=[500, 502, 503, 504]
        )
        adapter = HTTPAdapter(max_retries=retry)
        session.mount('http://', adapter)
        session.mount('https://', adapter)
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        return session

    def _ensure_scheme(self, url: str) -> str:
        """Ensure URL has a scheme (http/https)"""
        if not url.startswith(('http://', 'https://')):
            return f'https://{url}'
        return url

    def scrape_website(self, domain: str) -> List[str]:
        """
        Scrape phone numbers from company website
        Focuses on Contact Us, About, and main pages
        """
        phone_numbers = []

        # Common pages that might contain phone numbers
        paths_to_check = [
            '',
            '/contact',
            '/contact-us',
            '/contactus',
            '/about',
            '/about-us',
            '/support',
            '/help'
        ]

        base_url = self._ensure_scheme(domain)

        for path in paths_to_check:
            url = urljoin(base_url, path)
            try:
                logger.info(f"Checking {url}")
                response = self.session.get(url, timeout=self.timeout)
                response.raise_for_status()

                soup = BeautifulSoup(response.text, 'html.parser')

                # Extract text from the page
                text = soup.get_text()

                # Look for phone numbers in the text
                found_numbers = PhoneNumberNormalizer.extract_phone_numbers(text)
                phone_numbers.extend(found_numbers)

                # Also check href attributes that might contain tel: links
                tel_links = soup.find_all('a', href=re.compile(r'^tel:'))
                for link in tel_links:
                    tel_number = link['href'].replace('tel:', '')
                    phone_numbers.append(tel_number)

                # Small delay to be respectful
                time.sleep(0.5)

            except Exception as e:
                logger.debug(f"Error scraping {url}: {str(e)}")
                continue

        return list(set(phone_numbers))  # Remove duplicates


class GoogleSearcher:
    """Search Google for company phone numbers"""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })

    def search_company_phone(self, company_domain: str) -> List[str]:
        """
        Search Google for company phone numbers
        Note: This is a basic implementation. For production, consider using
        Google Custom Search API or SerpAPI
        """
        phone_numbers = []

        try:
            # Extract company name from domain
            company_name = urlparse(f'https://{company_domain}').netloc
            company_name = company_name.replace('www.', '').split('.')[0]

            # Search query
            query = f'{company_name} phone number contact'
            search_url = f'https://www.google.com/search?q={query}'

            logger.info(f"Searching Google: {query}")

            response = self.session.get(search_url, timeout=10)
            response.raise_for_status()

            # Extract phone numbers from the search results
            found_numbers = PhoneNumberNormalizer.extract_phone_numbers(response.text)
            phone_numbers.extend(found_numbers)

            # Be respectful with rate limiting
            time.sleep(2)

        except Exception as e:
            logger.debug(f"Error searching Google: {str(e)}")

        return list(set(phone_numbers))


class BoardlineClassifier:
    """Main classifier for boardline numbers"""

    def __init__(self):
        self.scraper = WebsiteScraper()
        self.searcher = GoogleSearcher()
        self.normalizer = PhoneNumberNormalizer()

    def classify(self, phone_number: str, company_domain: str) -> Dict[str, any]:
        """
        Classify if a phone number is a boardline number

        Returns:
            dict with keys: is_boardline, confidence, found_numbers, reasoning
        """
        logger.info(f"Classifying {phone_number} for {company_domain}")

        result = {
            'phone_number': phone_number,
            'company_domain': company_domain,
            'is_boardline': False,
            'confidence': 'low',
            'found_on_website': False,
            'found_on_google': False,
            'matching_numbers': [],
            'reasoning': ''
        }

        # Normalize the input phone number
        normalized_input = self.normalizer.normalize(phone_number)

        # Scrape website for phone numbers
        website_numbers = []
        try:
            website_numbers = self.scraper.scrape_website(company_domain)
            logger.info(f"Found {len(website_numbers)} numbers on website")
        except Exception as e:
            logger.error(f"Error scraping website: {str(e)}")

        # Search Google for phone numbers
        google_numbers = []
        try:
            google_numbers = self.searcher.search_company_phone(company_domain)
            logger.info(f"Found {len(google_numbers)} numbers from Google")
        except Exception as e:
            logger.error(f"Error searching Google: {str(e)}")

        # Combine all found numbers
        all_found_numbers = website_numbers + google_numbers

        # Check for matches
        matching_numbers = []
        for found_number in all_found_numbers:
            if self.normalizer.matches(phone_number, found_number):
                matching_numbers.append(found_number)

                # Check where it was found
                if found_number in website_numbers:
                    result['found_on_website'] = True
                if found_number in google_numbers:
                    result['found_on_google'] = True

        result['matching_numbers'] = matching_numbers

        # Determine if it's a boardline number
        if len(matching_numbers) > 0:
            result['is_boardline'] = True

            if result['found_on_website'] and result['found_on_google']:
                result['confidence'] = 'high'
                result['reasoning'] = 'Number found on both company website and Google search'
            elif result['found_on_website']:
                result['confidence'] = 'medium'
                result['reasoning'] = 'Number found on company website'
            elif result['found_on_google']:
                result['confidence'] = 'medium'
                result['reasoning'] = 'Number found in Google search results'
            else:
                result['confidence'] = 'low'
                result['reasoning'] = 'Number matched but source unclear'
        else:
            result['is_boardline'] = False
            result['confidence'] = 'medium'
            result['reasoning'] = 'Number not found on company website or Google search'

        return result

    def classify_batch(self, input_file: str, output_file: str):
        """
        Process a batch of phone numbers from CSV

        Input CSV format: phone_number, company_domain
        Output CSV format: phone_number, company_domain, is_boardline, confidence, reasoning
        """
        results = []

        # Read input CSV
        with open(input_file, 'r') as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        logger.info(f"Processing {len(rows)} phone numbers")

        # Process each row
        for i, row in enumerate(rows, 1):
            phone_number = row.get('phone_number', '').strip()
            company_domain = row.get('company_domain', '').strip()

            if not phone_number or not company_domain:
                logger.warning(f"Skipping row {i}: missing phone_number or company_domain")
                continue

            logger.info(f"Processing {i}/{len(rows)}: {phone_number} - {company_domain}")

            result = self.classify(phone_number, company_domain)
            results.append(result)

            # Small delay between requests
            time.sleep(1)

        # Write results to CSV
        if results:
            fieldnames = [
                'phone_number',
                'company_domain',
                'is_boardline',
                'confidence',
                'found_on_website',
                'found_on_google',
                'matching_numbers',
                'reasoning'
            ]

            with open(output_file, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()

                for result in results:
                    # Convert list to string for CSV
                    result['matching_numbers'] = '; '.join(result['matching_numbers'])
                    writer.writerow(result)

            logger.info(f"Results written to {output_file}")
        else:
            logger.warning("No results to write")


def main():
    parser = argparse.ArgumentParser(
        description='Classify phone numbers as boardline numbers or not'
    )
    parser.add_argument(
        'input_file',
        help='Input CSV file with columns: phone_number, company_domain'
    )
    parser.add_argument(
        'output_file',
        help='Output CSV file for results'
    )
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    classifier = BoardlineClassifier()
    classifier.classify_batch(args.input_file, args.output_file)

    logger.info("Classification complete!")


if __name__ == '__main__':
    main()
