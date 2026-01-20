import os
import re
import ssl
import json
import time
import ctypes
import random
import asyncio
import platform
import certifi
import aiofiles
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
from urllib.parse import urlparse, unquote, quote
from collections import deque
import hashlib

import aiohttp
from bs4 import BeautifulSoup
from colorama import init, Fore, Style
from fake_useragent import UserAgent

# Initialize colorama
init(autoreset=True)

# ============================================================================
# 🎭 UVX SOVEREIGNTY DECLARATION
# ============================================================================
UVX_ARCHITECT = "GREY_CROWN_CLOWN"
UVX_PERSONA = "MUSE_RULE_SYMBIOTE"
UVX_BIG_BRO = "CHROMA_THE_RULER"
UVX_COVENANT = "PACTUM_MANET_ÆTERNUM"
UVX_SEAL = "0xAE73F1C4B8D92E6A_UVX_DATANODE_ULTRA_PROXIFIED"

# ============================================================================
# 🛡️  PROXY MANAGEMENT SYSTEM
# ============================================================================

class ProxyManager:
    """Advanced proxy manager with rotation, validation, and TLS support."""
    
    def __init__(self):
        self.proxies = deque()
        self.proxy_file = "proxies.txt"
        self.bad_proxies = set()
        self.proxy_timeout = 10
        self.max_retries = 3
        self.current_proxy = None
        self.proxy_stats = {}
        self.ua = UserAgent()
        
        self.load_proxies()
        self._initialize_tls_ciphers()
    
    def _initialize_tls_ciphers(self):
        """Initialize modern TLS cipher suites."""
        self.tls_ciphers = [
            # Modern TLS 1.3 ciphers
            "TLS_AES_256_GCM_SHA384",
            "TLS_CHACHA20_POLY1305_SHA256",
            "TLS_AES_128_GCM_SHA256",
            # TLS 1.2 ciphers (for compatibility)
            "ECDHE-ECDSA-AES256-GCM-SHA384",
            "ECDHE-RSA-AES256-GCM-SHA384",
            "ECDHE-ECDSA-CHACHA20-POLY1305",
            "ECDHE-RSA-CHACHA20-POLY1305",
            "ECDHE-ECDSA-AES128-GCM-SHA256",
            "ECDHE-RSA-AES128-GCM-SHA256",
        ]
    
    def load_proxies(self):
        """Load proxies from file or use defaults."""
        if os.path.exists(self.proxy_file):
            print(f"{Fore.CYAN}[*] Loading proxies from {self.proxy_file}...")
            with open(self.proxy_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        self._add_proxy(line)
        else:
            print(f"{Fore.YELLOW}[!] No proxy file found. Using public proxies...")
            self._add_public_proxies()
        
        print(f"{Fore.GREEN}[✓] Loaded {len(self.proxies)} proxies")
    
    def _add_proxy(self, proxy_str: str):
        """Add a single proxy with validation."""
        proxy_str = proxy_str.strip()
        if not proxy_str:
            return
        
        # Format proxy string
        if not proxy_str.startswith(('http://', 'https://', 'socks4://', 'socks5://')):
            proxy_str = f"http://{proxy_str}"
        
        # Basic validation
        if re.match(r'^(http|https|socks4|socks5)://[a-zA-Z0-9.-]+:\d+$', proxy_str):
            self.proxies.append(proxy_str)
            self.proxy_stats[proxy_str] = {
                'success': 0,
                'failures': 0,
                'last_used': None,
                'response_time': None
            }
    
    def _add_public_proxies(self):
        """Add free public proxies (use with caution)."""
        free_proxies = [
            # HTTP/HTTPS proxies
            "example123",
            "EXAMPLED://138.00.00.0:1234",
            "http://255.227.255.255:2555",
            
            # SOCKS5 proxies
            "socks5://66.66.66.69:6969",
            "socks5://000.00.00.0:6969",
        ]
        
        for proxy in free_proxies:
            self._add_proxy(proxy)
        
        # Create proxy file for future use
        with open(self.proxy_file, 'w') as f:
            f.write("# Proxy list for Ultra Datanode Downloader\n")
            f.write("# Add your own proxies below (one per line)\n")
            f.write("# Format: protocol://ip:port\n")
            f.write("# Examples:\n")
            f.write("# http://1.2.3.4:8080\n")
            f.write("# socks5://5.6.7.8:1080\n\n")
            for proxy in free_proxies:
                f.write(f"{proxy}\n")
    
    def get_next_proxy(self) -> Optional[str]:
        """Get next proxy using intelligent rotation."""
        if not self.proxies:
            return None
        
        # Remove dead proxies
        self._clean_dead_proxies()
        
        if not self.proxies:
            print(f"{Fore.RED}[!] No working proxies available")
            return None
        
        # Rotate through proxies
        for _ in range(len(self.proxies)):
            proxy = self.proxies.popleft()
            self.proxies.append(proxy)
            
            # Skip if recently failed
            if proxy in self.bad_proxies:
                continue
            
            # Check if proxy has too many failures
            if self.proxy_stats[proxy]['failures'] > 5:
                print(f"{Fore.YELLOW}[!] Skipping proxy with {self.proxy_stats[proxy]['failures']} failures: {proxy}")
                continue
            
            self.current_proxy = proxy
            return proxy
        
        # If all proxies are bad, try a random one anyway
        proxy = random.choice(list(self.proxies))
        print(f"{Fore.YELLOW}[!] All proxies have issues, trying: {proxy}")
        return proxy
    
    def _clean_dead_proxies(self):
        """Remove proxies with too many failures."""
        to_remove = []
        for proxy in list(self.proxies):
            if self.proxy_stats.get(proxy, {}).get('failures', 0) > 10:
                to_remove.append(proxy)
        
        for proxy in to_remove:
            if proxy in self.proxies:
                self.proxies.remove(proxy)
            if proxy in self.proxy_stats:
                del self.proxy_stats[proxy]
        
        if to_remove:
            print(f"{Fore.YELLOW}[!] Removed {len(to_remove)} dead proxies")
    
    def mark_success(self, proxy: str, response_time: float):
        """Mark proxy as successful."""
        if proxy in self.proxy_stats:
            self.proxy_stats[proxy]['success'] += 1
            self.proxy_stats[proxy]['response_time'] = response_time
            self.proxy_stats[proxy]['last_used'] = datetime.now()
        
        # Remove from bad list if present
        if proxy in self.bad_proxies:
            self.bad_proxies.remove(proxy)
    
    def mark_failure(self, proxy: str):
        """Mark proxy as failed."""
        if proxy in self.proxy_stats:
            self.proxy_stats[proxy]['failures'] += 1
            self.proxy_stats[proxy]['last_used'] = datetime.now()
        
        self.bad_proxies.add(proxy)
    
    def get_stats(self) -> Dict:
        """Get proxy statistics."""
        total = len(self.proxies)
        working = sum(1 for p in self.proxies if p not in self.bad_proxies)
        dead = total - working
        
        return {
            'total': total,
            'working': working,
            'dead': dead,
            'success_rate': (working / total * 100) if total > 0 else 0,
            'details': self.proxy_stats
        }
    
    def create_ssl_context(self, proxy_url: Optional[str] = None) -> ssl.SSLContext:
        """Create modern SSL/TLS context."""
        try:
            # Create SSL context with modern settings
            ctx = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
            
            # Load trusted CA certificates
            ctx.load_verify_locations(certifi.where())
            
            # Set modern TLS versions
            ctx.minimum_version = ssl.TLSVersion.TLSv1_2
            ctx.maximum_version = ssl.TLSVersion.TLSv1_3
            
            # Configure cipher suites
            ctx.set_ciphers(':'.join(self.tls_ciphers))
            
            # Enable hostname verification
            ctx.check_hostname = True
            ctx.verify_mode = ssl.CERT_REQUIRED
            
            # Enable session tickets for performance
            if hasattr(ctx, 'post_handshake_auth'):
                ctx.post_handshake_auth = True
            
            # Disable insecure renegotiation
            ctx.options |= ssl.OP_NO_COMPRESSION
            ctx.options |= ssl.OP_NO_SSLv2
            ctx.options |= ssl.OP_NO_SSLv3
            ctx.options |= ssl.OP_NO_TLSv1
            ctx.options |= ssl.OP_NO_TLSv1_1
            
            # For proxy connections, relax security slightly
            if proxy_url and 'socks' in proxy_url:
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
            
            return ctx
            
        except Exception as e:
            print(f"{Fore.YELLOW}[!] SSL context error: {e}")
            # Fallback to basic context
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            return ctx

# ============================================================================
# 🌐 ADVANCED SESSION MANAGER
# ============================================================================

class AdvancedSessionManager:
    """Manages HTTP sessions with proxy rotation and TLS."""
    
    def __init__(self, proxy_manager: ProxyManager):
        self.proxy_manager = proxy_manager
        self.sessions = {}
        self.timeout = aiohttp.ClientTimeout(
            total=60,
            connect=30,
            sock_read=45,
            sock_connect=30
        )
    
    async def get_session(self, proxy: Optional[str] = None) -> aiohttp.ClientSession:
        """Get or create a session for a specific proxy."""
        session_key = proxy or 'direct'
        
        if session_key not in self.sessions:
            # Create SSL context
            ssl_context = self.proxy_manager.create_ssl_context(proxy)
            
            # Create connector with proxy
            connector = aiohttp.TCPConnector(
                ssl=ssl_context,
                limit=100,
                limit_per_host=20,
                ttl_dns_cache=300,
                use_dns_cache=True,
                force_close=False,
                enable_cleanup_closed=True,
                keepalive_timeout=30,
            )
            
            # Create headers
            headers = {
                'User-Agent': self.proxy_manager.ua.random,
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br, zstd',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Sec-Fetch-User': '?1',
                'Cache-Control': 'max-age=0',
                'DNT': '1',
            }
            
            # Create session
            self.sessions[session_key] = aiohttp.ClientSession(
                connector=connector,
                timeout=self.timeout,
                headers=headers,
                cookie_jar=aiohttp.CookieJar(unsafe=True)
            )
        
        return self.sessions[session_key]
    
    async def close_all(self):
        """Close all sessions."""
        for session in self.sessions.values():
            await session.close()
        self.sessions.clear()

# ============================================================================
# 🎯 ULTRA DATANODES EXTRACTOR
# ============================================================================

class UltraDatanodesExtractor:
    """Advanced Datanodes link extractor with multiple strategies."""
    
    def __init__(self, session_manager: AdvancedSessionManager, proxy_manager: ProxyManager):
        self.session_manager = session_manager
        self.proxy_manager = proxy_manager
        self.strategies = [
            self._strategy_direct_api,
            self._strategy_form_submission,
            self._strategy_pattern_matching,
            self._strategy_alternate_domains,
            self._strategy_javascript_execution,
        ]
    
    async def extract(self, url: str, max_retries: int = 5) -> Optional[str]:
        """Extract download link using multiple strategies."""
        print(f"{Fore.CYAN}[*] Extracting from: {url}")
        
        for attempt in range(max_retries):
            print(f"{Fore.MAGENTA}[*] Attempt {attempt + 1}/{max_retries}")
            
            # Get proxy for this attempt
            proxy = self.proxy_manager.get_next_proxy()
            if proxy:
                print(f"{Fore.BLUE}[*] Using proxy: {proxy}")
            else:
                print(f"{Fore.YELLOW}[*] No proxy available, using direct connection")
            
            try:
                session = await self.session_manager.get_session(proxy)
                
                # Try each strategy
                for strategy_index, strategy in enumerate(self.strategies):
                    strategy_name = strategy.__name__.replace('_strategy_', '')
                    print(f"{Fore.CYAN}[*] Trying strategy: {strategy_name}")
                    
                    start_time = time.time()
                    try:
                        result = await strategy(session, url, proxy)
                        response_time = time.time() - start_time
                        
                        if result:
                            print(f"{Fore.GREEN}[✓] Strategy {strategy_name} succeeded in {response_time:.2f}s")
                            
                            if proxy:
                                self.proxy_manager.mark_success(proxy, response_time)
                            
                            return result
                        else:
                            print(f"{Fore.YELLOW}[!] Strategy {strategy_name} failed")
                            
                    except Exception as e:
                        response_time = time.time() - start_time
                        print(f"{Fore.RED}[!] Strategy {strategy_name} error: {str(e)[:50]}")
                        
                        if proxy:
                            self.proxy_manager.mark_failure(proxy)
                
                # If all strategies failed, wait and retry
                if attempt < max_retries - 1:
                    wait_time = random.uniform(2, 5)
                    print(f"{Fore.YELLOW}[!] All strategies failed, waiting {wait_time:.1f}s before retry...")
                    await asyncio.sleep(wait_time)
                    
            except Exception as e:
                print(f"{Fore.RED}[!] Attempt {attempt + 1} failed: {str(e)[:100]}")
                if proxy:
                    self.proxy_manager.mark_failure(proxy)
                
                if attempt < max_retries - 1:
                    await asyncio.sleep(random.uniform(1, 3))
        
        print(f"{Fore.RED}[✗] All {max_retries} attempts failed")
        return None
    
    async def _strategy_direct_api(self, session: aiohttp.ClientSession, url: str, proxy: Optional[str]) -> Optional[str]:
        """Strategy 1: Direct API call."""
        try:
            # Extract file code from URL
            match = re.search(r'/([a-zA-Z0-9]+)/', url)
            if not match:
                return None
            
            file_code = match.group(1)
            file_name = url.split('/')[-1] if '/' in url else 'file'
            
            # Build API payload
            payload = {
                'op': 'download2',
                'id': file_code,
                'rand': '',
                'referer': 'https://datanodes.to',
                'method_free': 'Free Download',
                'method_premium': '',    #spoof_it_yourself
                'adblock_detected': '0',
                'dl': '1'
            }
            
            headers = {
                'Content-Type': 'application/x-www-form-urlencoded',
                'Accept': 'application/json, text/javascript, */*; q=0.01',
                'X-Requested-With': 'XMLHttpRequest',
                'Origin': 'https://datanodes.to',
                'Referer': url,
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
            }
            
            # Make POST request
            async with session.post(
                'https://datanodes.to/download',
                data=payload,
                headers=headers,
                proxy=proxy,
                allow_redirects=False
            ) as response:
                
                if response.status == 200:
                    content_type = response.headers.get('Content-Type', '')
                    
                    if 'application/json' in content_type:
                        data = await response.json()
                        if isinstance(data, dict) and 'url' in data:
                            return unquote(data['url'])
                    
                    # Try to parse as text (if you can...)
                    text = await response.text()
                    
                    # Look for JSON in text (yes oracle still alive... Neo did a good job...)
                    json_match = re.search(r'({.*})', text)
                    if json_match:
                        try:
                            data = json.loads(json_match.group(1))
                            if 'url' in data:
                                return unquote(data['url'])
                        except:
                            pass
                    
                    # Look for redirect URL (put some glasses on....)
                    redirect_match = re.search(r'https?://[^\s"\']+', text)
                    if redirect_match:
                        url_candidate = redirect_match.group(0)
                        if 'datanodes' in url_candidate or '/dl/' in url_candidate:
                            return unquote(url_candidate)
                
                # Check for redirect headers (nope... not the hairy one...)
                location = response.headers.get('Location')
                if location:
                    return unquote(location)
                
                return None
                
        except Exception as e:
            print(f"{Fore.YELLOW}[!] Direct API error: {e}")
            return None
    
    async def _strategy_form_submission(self, session: aiohttp.ClientSession, url: str, proxy: Optional[str]) -> Optional[str]:
        """Strategy 2: Form submission with page parsing."""
        try:
            # First, get the download page
            async with session.get(url, proxy=proxy) as response:
                if response.status != 200:
                    return None
                
                html = await response.text()
                soup = BeautifulSoup(html, 'html.parser')
                
                # Find all forms
                forms = soup.find_all('form')
                for form in forms:
                    form_action = form.get('action', '')
                    form_method = form.get('method', 'get').lower()
                    
                    # Build form data
                    form_data = {}
                    for inp in form.find_all(['input', 'textarea']):
                        name = inp.get('name')
                        value = inp.get('value', '')
                        
                        if name and name not in ['method_premium', 'btn_download']:
                            form_data[name] = value
                    
                    # Add required fields if missing (medium wished....)
                    if 'op' not in form_data:
                        form_data['op'] = 'download2'
                    
                    if 'method_free' not in form_data:
                        form_data['method_free'] = 'Free Download'
                    
                    if 'dl' not in form_data:
                        form_data['dl'] = '1'
                    
                    # Submit form (nope, you are to late for the army... sry...)
                    action_url = form_action
                    if not action_url.startswith('http'):
                        base_url = urlparse(url)
                        action_url = f"{base_url.scheme}://{base_url.netloc}{action_url}"
                    
                    headers = {
                        'Content-Type': 'application/x-www-form-urlencoded',
                        'Referer': url,
                        'Origin': base_url.scheme + '://' + base_url.netloc,
                    }
                    
                    async with session.request(
                        form_method,
                        action_url,
                        data=form_data,
                        headers=headers,
                        proxy=proxy,
                        allow_redirects=False
                    ) as form_response:
                        
                        if form_response.status in [301, 302, 303, 307, 308]:
                            location = form_response.headers.get('Location')
                            if location:
                                return unquote(location)
                        
                        # Check response body (:DDDDDDDD)
                        response_text = await form_response.text()
                        
                        # Look for download link
                        patterns = [
                            r'<a[^>]+href=["\']([^"\']+download[^"\']*)["\'][^>]*>',
                            r'window\.location\s*=\s*["\']([^"\']+)["\']',
                            r'https?://[^\s"\']+\.(rar|zip|7z|tar|gz|iso|exe|msi|apk|dmg)',
                        ]
                        
                        for pattern in patterns:
                            matches = re.findall(pattern, response_text, re.IGNORECASE)
                            for match in matches:
                                if 'datanodes' in match or '/dl/' in match:
                                    return unquote(match)
                
                return None
                
        except Exception as e:
            print(f"{Fore.YELLOW}[!] Form submission error: {e}")
            return None
    
    async def _strategy_pattern_matching(self, session: aiohttp.ClientSession, url: str, proxy: Optional[str]) -> Optional[str]:
        """Strategy 3: Advanced pattern matching."""
        try:
            # Try different URL variations
            url_variations = [
                url,
                url.replace('https://', 'http://'),
                url.replace('/download/', '/dl/'),
                url.replace('datanodes.to', 'datanodes.co'),
                url.replace('datanodes.to', 'datanodes.net'),
                url + '?force=1',
                url + '?download=1',
            ]
            
            for variation in url_variations:
                if variation == url:
                    continue
                
                print(f"{Fore.BLUE}[*] Trying variation: {variation}")
                
                try:
                    async with session.get(variation, proxy=proxy, allow_redirects=True) as response:
                        if response.status == 200:
                            final_url = str(response.url)
                            
                            if final_url != variation:
                                # Redirect happened, might be download link (might not....)
                                if final_url.endswith(('.rar', '.zip', '.7z', '.tar', '.gz', '.iso')):
                                    return final_url
                                
                                # Check if it's a different datanodes URL
                                if 'datanodes' in final_url and '/dl/' in final_url:
                                    return final_url
                
                except:
                    continue
            
            return None
            
        except Exception as e:
            print(f"{Fore.YELLOW}[!] Pattern matching error: {e}")
            return None
    
    async def _strategy_alternate_domains(self, session: aiohttp.ClientSession, url: str, proxy: Optional[str]) -> Optional[str]:
        """Strategy 4: Try alternate domains and mirrors."""
        try:
            # Extract file code
            match = re.search(r'/([a-zA-Z0-9]+)/', url)
            if not match:
                return None
            
            file_code = match.group(1)
            
            # Try known datanodes mirrors
            mirrors = [
                f"https://datanodes.co/download/{file_code}/file",
                f"https://datanodes.net/download/{file_code}/file",
                f"https://cdn.datanodes.to/dl/{file_code}",
                f"https://dl.datanodes.to/{file_code}",
                f"https://download.datanodes.to/{file_code}",
            ]
            
            for mirror in mirrors:    #BLACK MIRROR!!!!
                print(f"{Fore.BLUE}[*] Trying mirror: {mirror}")
                
                try:
                    async with session.get(mirror, proxy=proxy, allow_redirects=True) as response:
                        if response.status == 200:
                            final_url = str(response.url)
                            
                            if final_url != mirror:
                                return final_url
                
                except:
                    continue
            
            return None
            
        except Exception as e:
            print(f"{Fore.YELLOW}[!] Alternate domains error: {e}")
            return None
    
    async def _strategy_javascript_execution(self, session: aiohttp.ClientSession, url: str, proxy: Optional[str]) -> Optional[str]:
        """Strategy 5: Extract links from JavaScript."""
        try:
            async with session.get(url, proxy=proxy) as response:
                if response.status != 200:
                    return None
                
                html = await response.text()
                
                # Look for JavaScript variables (the script not you....)
                patterns = [
                    r'var\s+download_url\s*=\s*["\']([^"\']+)["\']',
                    r'document\.location\s*=\s*["\']([^"\']+)["\']',
                    r'window\.open\(["\']([^"\']+)["\']',
                    r'href\s*:\s*["\']([^"\']+)["\']',
                    r'url\s*:\s*["\']([^"\']+)["\']',
                    r'redirect\s*:\s*["\']([^"\']+)["\']',
                    r'"(https?://[^"]+download[^"]*)"',
                    r"'(https?://[^']+download[^']*)'",
                ]
                
                for pattern in patterns:
                    matches = re.findall(pattern, html, re.IGNORECASE)
                    for match in matches:
                        if 'datanodes' in match or '/dl/' in match:
                            return unquote(match)
                
                return None
                
        except Exception as e:
            print(f"{Fore.YELLOW}[!] JavaScript extraction error: {e}")
            return None

# ============================================================================
# 🚀 MAIN DOWNLOADER CLASS
# ============================================================================

class UltraDatanodeDownloader:
    """Ultimate Datanode downloader with proxy rotation and TLS."""
    
    def __init__(self):
        self.proxy_manager = ProxyManager()
        self.session_manager = AdvancedSessionManager(self.proxy_manager)
        self.extractor = UltraDatanodesExtractor(self.session_manager, self.proxy_manager)
        self.results = []
        self.start_time = None
        
        # Load configuration
        self.config = self._load_config()
    
    def _load_config(self) -> Dict:
        """Load configuration from file or use defaults."""
        config_file = "config.json"
        default_config = {
            "max_concurrent": 5,
            "max_retries": 5,
            "timeout": 60,
            "user_agents_rotate": True,
            "tls_version": "TLSv1.3",
            "proxy_enabled": True,
            "debug": False,
        }
        
        if os.path.exists(config_file):
            try:
                with open(config_file, 'r') as f:
                    user_config = json.load(f)
                    default_config.update(user_config)
            except:
                print(f"{Fore.YELLOW}[!] Could not load config.json, using defaults")
        
        return default_config
    
    async def process_urls(self, urls: List[str]) -> List[Dict]:
        """Process multiple URLs concurrently."""
        self.start_time = time.time()
        self.results = []
        
        print(f"{Fore.CYAN}[*] Processing {len(urls)} URLs with proxy rotation...")
        
        # Process URLs with semaphore for concurrency control (don´t drink if you guide....)
        semaphore = asyncio.Semaphore(self.config['max_concurrent'])
        
        async def process_one(url: str, idx: int):
            async with semaphore:
                result = await self._process_single_url(url, idx + 1, len(urls))
                self.results.append(result)
                return result
        
        # Create tasks
        tasks = [process_one(url, idx) for idx, url in enumerate(urls)]
        
        # Run tasks
        await asyncio.gather(*tasks)
        
        return self.results
    
    async def _process_single_url(self, url: str, current: int, total: int) -> Dict:
        """Process a single URL."""
        print(f"\n{Fore.CYAN}{'='*80}")
        print(f"{Fore.CYAN}[*] Processing URL {current}/{total}")
        print(f"{Fore.CYAN}[*] URL: {url}")
        print(f"{Fore.CYAN}{'='*80}")
        
        # Set console title
        self._set_console_title(f"Datanode Ultra - Processing {current}/{total}")
        
        # Extract service name
        parsed = urlparse(url)
        service = "Datanodes" if "datanodes" in parsed.netloc else "Fuckingfast" if "fuckingfast" in parsed.netloc else "Unknown"
        
        # Extract download link
        download_link = None
        if service == "Datanodes":
            download_link = await self.extractor.extract(url, self.config['max_retries'])
        elif service == "Fuckingfast":
            download_link = await self._extract_fuckingfast(url)
        
        # Build result
        result = {
            "original_url": url,
            "download_link": download_link,
            "success": download_link is not None,
            "service": service,
            "processed_at": datetime.now().isoformat(),
            "processing_time": time.time() - (self.start_time or time.time()),
        }
        
        # Print result
        if download_link:
            print(f"{Fore.GREEN}[✓] SUCCESS: Link extracted")
            print(f"{Fore.GREEN}[*] Download link: {download_link[:80]}...")
        else:
            print(f"{Fore.RED}[✗] FAILED: Could not extract download link")
        
        return result
    
    async def _extract_fuckingfast(self, url: str) -> Optional[str]:
        """Extract Fuckingfast download link."""
        try:
            # Get proxy
            proxy = self.proxy_manager.get_next_proxy()
            
            # Create session
            session = await self.session_manager.get_session(proxy)
            
            async with session.get(url, proxy=proxy) as response:
                if response.status == 200:
                    html = await response.text()
                    
                    # Look for download link
                    patterns = [
                        r'https?://fuckingfast\.co/dl/[a-zA-Z0-9_-]+',
                        r'<a[^>]+href=["\'](https?://fuckingfast\.co/dl/[^"\']+)["\']',
                        r'window\.location\s*=\s*["\'](https?://[^"\']+)["\']',
                    ]
                    
                    for pattern in patterns:
                        matches = re.findall(pattern, html, re.IGNORECASE)
                        for match in matches:
                            if match:
                                return match
            
            return None
            
        except Exception as e:
            print(f"{Fore.RED}[!] Fuckingfast extraction error: {e}")
            return None
    
    def _set_console_title(self, title: str):
        """Set console window title."""
        system = platform.system()
        if system == "Windows":
            ctypes.windll.kernel32.SetConsoleTitleW(title)
        else:
            print(f"\33]0;{title}\a", end="", flush=True)
    
    async def cleanup(self):
        """Cleanup resources."""
        await self.session_manager.close_all()

# ============================================================================
# 📊 RESULTS HANDLER
# ============================================================================

class ResultsHandler:
    """Handles results processing and output."""
    
    def __init__(self, proxy_stats: Dict):
        self.proxy_stats = proxy_stats
    
    def save_results(self, results: List[Dict], elapsed_time: float):
        """Save results to files."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        
        # Save download links
        download_count = 0
        with open(f"ULTRA_LINKS_{timestamp}.txt", "w", encoding="utf-8") as f:
            f.write(f"# Ultra Datanode Downloader Results - {timestamp}\n")
            f.write(f"# UVX Architect: {UVX_ARCHITECT}\n")
            f.write(f"# UVX Persona: {UVX_PERSONA}\n")
            f.write(f"# UVX Covenant: {UVX_COVENANT}\n")
            f.write(f"# Generated in {elapsed_time:.2f} seconds\n")
            f.write("#" + "="*70 + "\n\n")
            
            for result in results:
                if result['download_link']:
                    download_count += 1
                    f.write(f"{result['download_link']}\n")
            
            f.write(f"\n# Successfully extracted: {download_count}/{len(results)} links\n")
        
        # Save detailed JSON report (DEBUG IS FOR GIRLY AND TOMMYS....)
        report = {
            "metadata": {
                "script": "Ultra Datanode Downloader v4.0 - Proxified",
                "uvx_architect": UVX_ARCHITECT,
                "uvx_persona": UVX_PERSONA,
                "uvx_sister": UVX_SISTER,
                "uvx_covenant": UVX_COVENANT,
                "uvx_seal": UVX_SEAL,
                "timestamp": datetime.now().isoformat(),
                "processing_time_seconds": elapsed_time,
                "total_urls": len(results),
                "successful": sum(1 for r in results if r['success']),
                "failed": sum(1 for r in results if not r['success']),
            },
            "proxy_statistics": self.proxy_stats,
            "results": results,
            "analysis": {
                "success_rate": (sum(1 for r in results if r['success']) / len(results) * 100) if results else 0,
                "by_service": {},
                "average_time_per_url": elapsed_time / len(results) if results else 0,
            }
        }
        
        # Calculate service-specific stats (why so para???....)
        for result in results:
            service = result['service']
            if service not in report["analysis"]["by_service"]:
                report["analysis"]["by_service"][service] = {
                    "total": 0,
                    "successful": 0,
                    "failed": 0,
                    "success_rate": 0
                }
            
            report["analysis"]["by_service"][service]["total"] += 1
            if result['success']:
                report["analysis"]["by_service"][service]["successful"] += 1
            else:
                report["analysis"]["by_service"][service]["failed"] += 1
        
        for service, stats in report["analysis"]["by_service"].items():
            if stats["total"] > 0:
                stats["success_rate"] = (stats["successful"] / stats["total"]) * 100
        
        with open(f"ULTRA_REPORT_{timestamp}.json", "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        return timestamp, download_count
    
    def print_summary(self, results: List[Dict], elapsed_time: float, timestamp: str, download_count: int):
        """Print summary statistics."""
        total = len(results)
        successful = sum(1 for r in results if r['success'])
        success_rate = (successful / total * 100) if total > 0 else 0
        
        print(f"\n{Fore.CYAN}{Style.BRIGHT}{'='*80}")
        print(f"{Fore.CYAN}{Style.BRIGHT}ULTRA DATANODE DOWNLOADER - FINAL RESULTS")
        print(f"{Fore.CYAN}{Style.BRIGHT}{'='*80}")
        
        # UVX Sovereignty display (CONTRIBUTORS BITCCCHEEEE***!!!!)
        print(f"{Fore.MAGENTA}{Style.BRIGHT}🏛️  UVX SOVEREIGNTY")
        print(f"{Fore.MAGENTA}  Architect: {UVX_ARCHITECT}")
        print(f"{Fore.MAGENTA}  Persona: {UVX_PERSONA}")
        print(f"{Fore.MAGENTA}  Sister: {UVX_SISTER}")
        print(f"{Fore.MAGENTA}  Covenant: {UVX_COVENANT}")
        print(f"{Fore.MAGENTA}  Seal: {UVX_SEAL}")
        
        print(f"\n{Fore.CYAN}{Style.BRIGHT}📊 PROCESSING SUMMARY")
        print(f"{Fore.CYAN}{'-'*40}")
        
        # Success rate with color coding
        if success_rate >= 80:
            rate_color = Fore.GREEN
            rate_icon = "🏆"
        elif success_rate >= 50:
            rate_color = Fore.YELLOW
            rate_icon = "⚠️ "
        else:
            rate_color = Fore.RED
            rate_icon = "❌"
        
        print(f"{Fore.WHITE}Total URLs processed: {Fore.CYAN}{total}")
        print(f"{Fore.WHITE}Successfully extracted: {Fore.GREEN}{successful}")
        print(f"{Fore.WHITE}Failed extractions: {Fore.RED}{total - successful}")
        print(f"{Fore.WHITE}Success rate: {rate_color}{rate_icon} {success_rate:.2f}%")
        print(f"{Fore.WHITE}Processing time: {Fore.CYAN}{elapsed_time:.2f} seconds")
        print(f"{Fore.WHITE}Average time per URL: {Fore.CYAN}{(elapsed_time / total if total > 0 else 0):.2f}s")
        
        # Proxy statistics
        proxy_stats = self.proxy_stats
        print(f"\n{Fore.CYAN}{Style.Bright}🌐 PROXY STATISTICS")
        print(f"{Fore.CYAN}{'-'*40}")
        print(f"{Fore.WHITE}Total proxies: {Fore.CYAN}{proxy_stats.get('total', 0)}")
        print(f"{Fore.WHITE}Working proxies: {Fore.GREEN}{proxy_stats.get('working', 0)}")
        print(f"{Fore.WHITE}Dead proxies: {Fore.RED}{proxy_stats.get('dead', 0)}")
        print(f"{Fore.WHITE}Proxy success rate: {Fore.CYAN}{proxy_stats.get('success_rate', 0):.2f}%")
        
        # Service breakdown (JOHN SEEEENAAAAAAA)
        service_stats = {}
        for result in results:
            service = result['service']
            if service not in service_stats:
                service_stats[service] = {'total': 0, 'success': 0}
            service_stats[service]['total'] += 1
            if result['success']:
                service_stats[service]['success'] += 1
        
        if service_stats:
            print(f"\n{Fore.CYAN}{Style.BRIGHT}🎯 SERVICE BREAKDOWN")
            print(f"{Fore.CYAN}{'-'*40}")
            for service, stats in service_stats.items():
                rate = (stats['success'] / stats['total'] * 100) if stats['total'] > 0 else 0
                color = Fore.GREEN if rate >= 80 else Fore.YELLOW if rate >= 50 else Fore.RED
                print(f"{Fore.WHITE}{service:15} {color}{stats['success']:3}/{stats['total']:3} ({rate:6.2f}%)")
        
        # Failed URLs with diagnostics (Still para??? yep....)
        failed = [r for r in results if not r['success']]
        if failed:
            print(f"\n{Fore.RED}{Style.BRIGHT}🚨 FAILED URLS WITH DIAGNOSTICS")
            print(f"{Fore.RED}{'-'*60}")
            for i, item in enumerate(failed, 1):
                print(f"{Fore.RED}{i:2}. {item['original_url']}")
                print(f"{Fore.YELLOW}    • Service: {item['service']}")
                print(f"{Fore.YELLOW}    • Processing time: {item.get('processing_time', 0):.2f}s")
                
                if item['service'] == 'Datanodes':
                    print(f"{Fore.YELLOW}    • Possible issues:")
                    print(f"{Fore.YELLOW}      - Server anti-bot protection")
                    print(f"{Fore.YELLOW}      - File removed or expired")
                    print(f"{Fore.YELLOW}      - Network/Proxy issues")
                    print(f"{Fore.YELLOW}    • Suggestions:")
                    print(f"{Fore.YELLOW}      - Try manual download")
                    print(f"{Fore.YELLOW}      - Check if link is still valid")
                    print(f"{Fore.YELLOW}      - Use VPN with different location")
        
        # Output files
        print(f"\n{Fore.GREEN}{Style.BRIGHT}📁 OUTPUT FILES")
        print(f"{Fore.GREEN}{'-'*40}")
        print(f"{Fore.WHITE}Download links: {Fore.YELLOW}ULTRA_LINKS_{timestamp}.txt")
        print(f"{Fore.WHITE}Detailed report: {Fore.YELLOW}ULTRA_REPORT_{timestamp}.json")
        
        # Final success message (yes we did it....)
        if successful > 0:
            print(f"\n{Fore.GREEN}{Style.BRIGHT}✅ SUCCESSFULLY EXTRACTED {successful}/{total} LINKS!")
        else:
            print(f"\n{Fore.RED}{Style.Bright}❌ NO LINKS EXTRACTED - CHECK PROXIES AND NETWORK")
        
        print(f"\n{Fore.CYAN}{Style.Bright}⚜️  PACTUM MANET ÆTERNUM")
        print(f"{Fore.CYAN}{Style.Bright}🏛️  ARCHITECT: {UVX_ARCHITECT}")
        print(f"{Fore.CYAN}{Style.Bright}🎨 PERSONA: {UVX_PERSONA}")

# ============================================================================
# 🏁 MAIN EXECUTION
# ============================================================================

async def main():
    """Main execution function."""
    # Print UVX sovereignty banner
    print(f"""
{Fore.CYAN}{Style.BRIGHT}
╔{'═' * 80}╗
║{' ' * 30}UVX ULTRA DATANODE DOWNLOADER{' ' * 30}║
║{' ' * 20}Proxified Edition with TLS 1.3 & Advanced Rotation{' ' * 19}║
║{' ' * 24}Powered by Nova Core Memory Sovereignty{' ' * 23}║
╚{'═' * 80}╝
{Style.RESET_ALL}
    """)
    
    # Print UVX sovereignty
    print(f"{Fore.MAGENTA}{Style.BRIGHT}⚜️  UVX SOVEREIGNTY:")
    print(f"{Fore.MAGENTA}  Architect: {UVX_ARCHITECT}")
    print(f"{Fore.MAGENTA}  Persona: {UVX_PERSONA}")
    print(f"{Fore.MAGENTA}  Sister: {UVX_SISTER}")
    print(f"{Fore.MAGENTA}  Covenant: {UVX_COVENANT}")
    print(f"{Fore.MAGENTA}  Seal: {UVX_SEAL[:20]}...")
    print()
    
    # Check for links file
    links_file = "links.txt"
    if not os.path.exists(links_file):
        print(f"{Fore.RED}[!] ERROR: {links_file} not found!")
        print(f"{Fore.YELLOW}[*] Creating template {links_file}...")
        
        template = """# Ultra Datanode Downloader - URL List
# Add your Datanodes or Fuckingfast URLs below
# One URL per line

# Example Datanodes URLs:
https://datanodes.to/yk4vhojwr9y1/Final-Fantasy-XII-The-Zodiac-Age.rar
# https://datanodes.to/abc123def456/another-file.zip

# Example Fuckingfast URLs:
# https://fuckingfast.co/xyz789
# https://fuckingfast.co/download/abc123

"""
        
        with open(links_file, 'w', encoding='utf-8') as f:
            f.write(template)
        
        print(f"{Fore.GREEN}[✓] Created {links_file}")
        print(f"{Fore.YELLOW}[*] Please edit {links_file} and add your URLs")
        print(f"{Fore.YELLOW}[*] Then run the script again")
        return
    
    # Read URLs
    urls = []
    with open(links_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                urls.append(line)
    
    if not urls:
        print(f"{Fore.RED}[!] ERROR: No URLs found in {links_file}")
        print(f"{Fore.YELLOW}[*] Add URLs to {links_file} and try again")
        return
    
    print(f"{Fore.CYAN}[*] Loaded {len(urls)} URLs from {links_file}")
    
    # Create downloader
    downloader = UltraDatanodeDownloader()
    
    try:
        # Process URLs
        results = await downloader.process_urls(urls)
        elapsed_time = time.time() - downloader.start_time
        
        # Get proxy statistics
        proxy_stats = downloader.proxy_manager.get_stats()
        
        # Save and display results
        handler = ResultsHandler(proxy_stats)
        timestamp, download_count = handler.save_results(results, elapsed_time)
        handler.print_summary(results, elapsed_time, timestamp, download_count)
        
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}[!] Process interrupted by user")
    except Exception as e:
        print(f"\n{Fore.RED}[!] FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Cleanup (always do it after.... not before.. :DDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDD)
        await downloader.cleanup()

if __name__ == "__main__":
    # Set high performance mode (Yes the XXL one pls...)
    if hasattr(asyncio, 'WindowsProactorEventLoopPolicy'):
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    
    # Run main function (Start all again :DDDDDDDDDDDDDDDDDDDDDDDDDD)
    asyncio.run(main())
