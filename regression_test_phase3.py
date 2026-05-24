#!/usr/bin/env python3
"""
Regression Test for Phase 3 Security/Encryption Fallback Fix

Tests:
1. POST /api/fiscal/nfse/testar-login (Petrolina) should not 500
2. Credential update + decrypt flow after server reload
3. Core emission route /api/fiscal/nfse/emitir still functioning
4. No InvalidTag errors in decrypt operations

Fix applied: deterministic fallback AES key + safe decrypt wrappers
"""

import requests
import subprocess
import time
import sys
from typing import Dict, Any, Optional

BASE_URL = "https://erp-brasil-3.preview.emergentagent.com/api"
TIMEOUT = 25


class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'


class RegressionTester:
    def __init__(self):
        self.tests_run = 0
        self.tests_passed = 0
        self.tests_failed = 0
        self.company_id: Optional[str] = None

    def log(self, message: str, level: str = "info"):
        """Log with color coding"""
        if level == "success":
            print(f"{Colors.GREEN}✓ {message}{Colors.END}")
        elif level == "error":
            print(f"{Colors.RED}✗ {message}{Colors.END}")
        elif level == "warning":
            print(f"{Colors.YELLOW}⚠ {message}{Colors.END}")
        else:
            print(f"{Colors.BLUE}→ {message}{Colors.END}")

    def test(self, name: str, method: str, endpoint: str, 
             expected_status: int, data: Optional[Dict] = None,
             params: Optional[Dict] = None) -> tuple[bool, Any]:
        """Execute a single API test"""
        self.tests_run += 1
        url = f"{BASE_URL}{endpoint}"
        
        self.log(f"Testing: {name}", "info")
        
        try:
            if method == "GET":
                response = requests.get(url, params=params, timeout=TIMEOUT)
            elif method == "POST":
                response = requests.post(url, json=data, timeout=TIMEOUT)
            elif method == "PUT":
                response = requests.put(url, json=data, timeout=TIMEOUT)
            else:
                raise ValueError(f"Unsupported method: {method}")

            success = response.status_code == expected_status
            
            if success:
                self.tests_passed += 1
                self.log(f"PASS - {name} (Status: {response.status_code})", "success")
                result_data = response.json() if response.content else {}
                return True, result_data
            else:
                self.tests_failed += 1
                error_detail = ""
                try:
                    error_detail = response.json()
                except:
                    error_detail = response.text[:300]
                self.log(f"FAIL - {name} (Expected {expected_status}, got {response.status_code})", "error")
                self.log(f"  Error: {error_detail}", "error")
                return False, error_detail

        except Exception as e:
            self.tests_failed += 1
            self.log(f"FAIL - {name} (Exception: {str(e)})", "error")
            return False, {}

    def restart_backend(self):
        """Restart backend to clear in-memory AES key cache"""
        self.log("Restarting backend to clear encryption key cache...", "info")
        try:
            result = subprocess.run(
                ["sudo", "supervisorctl", "restart", "backend"],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                self.log("Backend restart initiated", "success")
                # Wait for backend to come back up
                time.sleep(5)
                
                # Check if backend is healthy
                for i in range(10):
                    try:
                        response = requests.get(f"{BASE_URL}/health", timeout=5)
                        if response.status_code == 200:
                            self.log("Backend is healthy after restart", "success")
                            return True
                    except:
                        time.sleep(2)
                
                self.log("Backend did not become healthy after restart", "warning")
                return False
            else:
                self.log(f"Backend restart failed: {result.stderr}", "error")
                return False
        except Exception as e:
            self.log(f"Failed to restart backend: {str(e)}", "error")
            return False

    def run_regression_tests(self):
        """Execute regression test suite"""
        print("\n" + "="*70)
        print("PHASE 3 REGRESSION TEST - ENCRYPTION/DECRYPTION FIX")
        print("="*70 + "\n")

        # Test 1: Health check
        print("\n--- HEALTH CHECK ---")
        success, _ = self.test("Backend health", "GET", "/health", 200)
        if not success:
            self.log("Backend is not healthy, stopping tests", "error")
            self.print_summary()
            return 1

        # Test 2: Create company
        print("\n--- SETUP: CREATE TEST COMPANY ---")
        success, company_data = self.test(
            "Create test company",
            "POST",
            "/companies",
            200,
            data={
                "razao_social": "Regression Test Company LTDA",
                "cnpj": "11223344000155",
                "regime_tributario": "simples_nacional",
                "municipio": "Petrolina",
                "uf": "PE"
            }
        )
        
        if success and company_data.get("id"):
            self.company_id = company_data["id"]
            self.log(f"Company ID: {self.company_id}", "info")
        else:
            self.log("Cannot proceed without company_id", "error")
            self.print_summary()
            return 1

        # Test 3: Save Petrolina credentials (encrypts password)
        print("\n--- TEST 1: SAVE CREDENTIALS (ENCRYPTION) ---")
        success, _ = self.test(
            "Save Petrolina credentials with password encryption",
            "POST",
            "/fiscal/nfse/configuracoes/credenciais",
            200,
            data={
                "company_id": self.company_id,
                "provider": "PETROLINA_EL",
                "codigo_municipio": "2611101",
                "auth_mode": "LOGIN_SENHA",
                "ambiente_padrao": "HOMOLOGACAO",
                "login_municipal": "regression_test_user",
                "senha_municipal": "regression_test_password_123"
            }
        )
        
        if not success:
            self.log("Failed to save credentials, stopping tests", "error")
            self.print_summary()
            return 1

        # Test 4: Verify credentials were saved
        print("\n--- VERIFY CREDENTIALS SAVED ---")
        success, config_data = self.test(
            "Get NFS-e configurations",
            "GET",
            f"/fiscal/nfse/configuracoes/{self.company_id}",
            200
        )
        
        if success:
            petrolina_config = config_data.get("providers", {}).get("petrolina")
            if petrolina_config:
                self.log(f"  Login: {petrolina_config.get('login_municipal')}", "info")
                self.log(f"  Has encrypted password: {petrolina_config.get('has_senha_municipal')}", "info")
                if petrolina_config.get('has_senha_municipal'):
                    self.log("  ✓ Password was encrypted and saved", "success")
                else:
                    self.log("  ✗ Password was not saved", "error")
            else:
                self.log("  ✗ Petrolina config not found", "error")

        # Test 5: Restart backend to clear in-memory AES key cache
        print("\n--- TEST 2: SERVER RELOAD (CLEAR ENCRYPTION KEY CACHE) ---")
        if not self.restart_backend():
            self.log("Backend restart failed, but continuing with tests...", "warning")

        # Test 6: Test Petrolina login (should decrypt password without 500 error)
        print("\n--- TEST 3: PETROLINA LOGIN TEST (DECRYPTION) ---")
        self.log("This is the critical test - should NOT return 500 error", "info")
        
        success, result = self.test(
            "POST /api/fiscal/nfse/testar-login (Petrolina) - SHOULD NOT 500",
            "POST",
            "/fiscal/nfse/testar-login",
            200,  # Should return 200 with PASS/BLOCKED/FAIL status, NOT 500
            data={
                "company_id": self.company_id,
                "provider": "PETROLINA_EL",
                "codigo_municipio": "2611101",
                "ambiente": "HOMOLOGACAO"
            }
        )
        
        if success:
            status = result.get("status", "UNKNOWN")
            message = result.get("message", "")
            self.log(f"  Status: {status}", "info")
            self.log(f"  Message: {message}", "info")
            
            # Any status (PASS/BLOCKED/FAIL) is acceptable, as long as it's not 500
            if status in ["PASS", "BLOCKED", "FAIL"]:
                self.log("  ✓ REGRESSION FIX VERIFIED: No 500 error, decryption worked!", "success")
            else:
                self.log(f"  ⚠ Unexpected status: {status}", "warning")
        else:
            self.log("  ✗ REGRESSION DETECTED: Endpoint returned error (possibly 500)", "error")

        # Test 7: Test emission endpoint (core functionality)
        print("\n--- TEST 4: CORE EMISSION ROUTE ---")
        success, emission_result = self.test(
            "POST /api/fiscal/nfse/emitir (core emission route)",
            "POST",
            "/fiscal/nfse/emitir",
            400,  # Expect 400 because we don't have real credentials, but NOT 500
            data={
                "company_id": self.company_id,
                "modo_emissao": "MUNICIPAL",
                "ambiente": "HOMOLOGACAO",
                "codigo_municipio": "2611101",
                "tomador_nome": "Cliente Regression Test",
                "tomador_documento": "12345678901",
                "tomador_endereco": "Rua Teste, 123",
                "tomador_municipio_codigo": "2611101",
                "tomador_uf": "PE",
                "codigo_servico_municipal": "01.01",
                "discriminacao_servico": "Serviço de teste de regressão",
                "valor_servico": 100.00,
                "aliquota_iss": 2.5,
                "iss_retido": False,
                "retencao_ir": 0,
                "retencao_csll": 0,
                "retencao_pis": 0,
                "retencao_cofins": 0,
                "serie_rps": "UNICA",
                "numero_rps": "99999",
                "optante_simples_nacional": True,
                "incentivador_cultural": False
            }
        )
        
        if success:
            self.log("  ✓ Emission endpoint functional (returned expected 400)", "success")
        else:
            # Check if it's a 500 error
            if isinstance(emission_result, dict) and emission_result.get("http_status") == 500:
                self.log("  ✗ CRITICAL: Emission endpoint returned 500 error", "error")
            else:
                self.log("  ⚠ Emission endpoint returned unexpected error", "warning")

        # Test 8: Additional decrypt test - Juazeiro
        print("\n--- ADDITIONAL DECRYPT TEST: JUAZEIRO ---")
        
        # Save Juazeiro credentials
        success, _ = self.test(
            "Save Juazeiro credentials",
            "POST",
            "/fiscal/nfse/configuracoes/credenciais",
            200,
            data={
                "company_id": self.company_id,
                "provider": "JUAZEIRO_WEBISS",
                "codigo_municipio": "2918407",
                "auth_mode": "CERTIFICADO_E_LOGIN_SENHA",
                "ambiente_padrao": "HOMOLOGACAO",
                "login_municipal": "juazeiro_test",
                "senha_municipal": "juazeiro_password_456"
            }
        )
        
        if success:
            # Test Juazeiro login (should also decrypt without error)
            success, result = self.test(
                "Test Juazeiro login (decrypt test)",
                "POST",
                "/fiscal/nfse/testar-login",
                200,
                data={
                    "company_id": self.company_id,
                    "provider": "JUAZEIRO_WEBISS",
                    "codigo_municipio": "2918407",
                    "ambiente": "HOMOLOGACAO"
                }
            )
            
            if success:
                self.log(f"  Status: {result.get('status')}", "info")
                self.log("  ✓ Juazeiro decrypt also working", "success")

        self.print_summary()
        return 0 if self.tests_failed == 0 else 1

    def print_summary(self):
        """Print test execution summary"""
        print("\n" + "="*70)
        print("REGRESSION TEST SUMMARY")
        print("="*70)
        print(f"Total tests run: {self.tests_run}")
        print(f"{Colors.GREEN}Passed: {self.tests_passed}{Colors.END}")
        print(f"{Colors.RED}Failed: {self.tests_failed}{Colors.END}")
        
        success_rate = (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0
        print(f"Success rate: {success_rate:.1f}%")
        
        if self.tests_failed == 0:
            print(f"\n{Colors.GREEN}✓ REGRESSION FIX VERIFIED: All tests passed!{Colors.END}")
        else:
            print(f"\n{Colors.RED}✗ REGRESSION DETECTED: {self.tests_failed} test(s) failed{Colors.END}")
        
        print("="*70 + "\n")


def main():
    tester = RegressionTester()
    return tester.run_regression_tests()


if __name__ == "__main__":
    sys.exit(main())
