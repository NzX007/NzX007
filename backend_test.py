#!/usr/bin/env python3
"""
Backend API Test Suite for ERP Brasil Fiscal
Tests all endpoints without real credentials (expecting BLOCKED states)
"""

import requests
import sys
from datetime import datetime
from typing import Dict, Any, Optional

# Backend URL from environment
BASE_URL = "https://erp-brasil-3.preview.emergentagent.com/api"
TIMEOUT = 20


class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'


class APITester:
    def __init__(self):
        self.tests_run = 0
        self.tests_passed = 0
        self.tests_failed = 0
        self.company_id: Optional[str] = None
        self.customer_id: Optional[str] = None
        self.service_id: Optional[str] = None
        self.results = []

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
                self.results.append({
                    "test": name,
                    "status": "PASS",
                    "http_status": response.status_code,
                    "data": result_data
                })
                return True, result_data
            else:
                self.tests_failed += 1
                error_detail = ""
                try:
                    error_detail = response.json()
                except:
                    error_detail = response.text[:200]
                self.log(f"FAIL - {name} (Expected {expected_status}, got {response.status_code})", "error")
                self.log(f"  Error: {error_detail}", "error")
                self.results.append({
                    "test": name,
                    "status": "FAIL",
                    "http_status": response.status_code,
                    "expected": expected_status,
                    "error": error_detail
                })
                return False, {}

        except requests.exceptions.Timeout:
            self.tests_failed += 1
            self.log(f"FAIL - {name} (Timeout after {TIMEOUT}s)", "error")
            self.results.append({
                "test": name,
                "status": "FAIL",
                "error": "Request timeout"
            })
            return False, {}
        except Exception as e:
            self.tests_failed += 1
            self.log(f"FAIL - {name} (Exception: {str(e)})", "error")
            self.results.append({
                "test": name,
                "status": "FAIL",
                "error": str(e)
            })
            return False, {}

    def run_all_tests(self):
        """Execute all test suites"""
        print("\n" + "="*70)
        print("ERP BRASIL FISCAL - BACKEND API TEST SUITE")
        print("="*70 + "\n")

        # 1. Health checks
        print("\n--- HEALTH CHECKS ---")
        self.test("Root endpoint", "GET", "/", 200)
        self.test("Health endpoint", "GET", "/health", 200)

        # 2. Company CRUD
        print("\n--- COMPANY MANAGEMENT ---")
        success, company_data = self.test(
            "Create company",
            "POST",
            "/companies",
            200,
            data={
                "razao_social": "Empresa Teste Fiscal LTDA",
                "cnpj": "12345678000199",
                "regime_tributario": "simples_nacional",
                "municipio": "Petrolina",
                "uf": "PE"
            }
        )
        
        if success and company_data.get("id"):
            self.company_id = company_data["id"]
            self.log(f"Company ID: {self.company_id}", "info")
        
        self.test("List companies", "GET", "/companies", 200)

        if not self.company_id:
            self.log("Cannot proceed without company_id - stopping company-dependent tests", "error")
            self.print_summary()
            return 1

        # 3. Customer CRUD
        print("\n--- CUSTOMER MANAGEMENT ---")
        success, customer_data = self.test(
            "Create customer",
            "POST",
            "/customers",
            200,
            data={
                "company_id": self.company_id,
                "nome": "Cliente Teste Silva",
                "documento": "12345678901",
                "email": "cliente@teste.com"
            }
        )
        
        if success and customer_data.get("id"):
            self.customer_id = customer_data["id"]
        
        self.test(
            "List customers",
            "GET",
            "/customers",
            200,
            params={"company_id": self.company_id}
        )

        # 4. Service CRUD
        print("\n--- SERVICE MANAGEMENT ---")
        success, service_data = self.test(
            "Create service",
            "POST",
            "/services",
            200,
            data={
                "company_id": self.company_id,
                "nome": "Consultoria Fiscal",
                "codigo_servico_municipal": "01.01",
                "valor_unitario": 150.00
            }
        )
        
        if success and service_data.get("id"):
            self.service_id = service_data["id"]
        
        self.test(
            "List services",
            "GET",
            "/services",
            200,
            params={"company_id": self.company_id}
        )

        # 5. NFS-e Configuration - Petrolina
        print("\n--- NFS-E CONFIGURATION: PETROLINA ---")
        self.test(
            "Save Petrolina config",
            "PUT",
            "/nfse/petrolina/config",
            200,
            data={
                "company_id": self.company_id,
                "login_municipal": "teste_user",
                "senha_municipal": "teste_senha",
                "login_endpoint": "https://petrolina.pe.gov.br/nfs/login"
            }
        )

        # 6. NFS-e Configuration - Juazeiro
        print("\n--- NFS-E CONFIGURATION: JUAZEIRO ---")
        self.test(
            "Save Juazeiro config",
            "PUT",
            "/nfse/juazeiro/config",
            200,
            data={
                "company_id": self.company_id,
                "login_municipal": "teste_juazeiro",
                "senha_municipal": "teste_senha_jua"
            }
        )

        # 7. NFS-e Configuration - Nacional
        print("\n--- NFS-E CONFIGURATION: EMISSOR NACIONAL ---")
        self.test(
            "Save Nacional config",
            "PUT",
            "/nfse/nacional/config",
            200,
            data={
                "company_id": self.company_id,
                "environment": "producao_restrita"
            }
        )

        # 8. Get all NFS-e configs
        print("\n--- RETRIEVE NFS-E CONFIGURATIONS ---")
        self.test(
            "Get NFS-e configs",
            "GET",
            f"/nfse/config/{self.company_id}",
            200
        )

        # 9. Test Petrolina connection (expect BLOCKED without real credentials)
        print("\n--- PETROLINA INTEGRATION TESTS ---")
        success, result = self.test(
            "Test Petrolina connection",
            "POST",
            "/nfse/petrolina/test-connection",
            200,
            data={"company_id": self.company_id}
        )
        
        if success:
            status = result.get("status", "UNKNOWN")
            message = result.get("message", "")
            correlation_id = result.get("correlation_id", "")
            self.log(f"  Status: {status}", "info")
            self.log(f"  Message: {message}", "info")
            self.log(f"  CorrelationId: {correlation_id}", "info")
            
            if status == "BLOCKED":
                self.log("  ✓ Correctly returned BLOCKED status (no real credentials)", "success")

        # 10. Test Juazeiro certificate (expect BLOCKED without certificate)
        print("\n--- JUAZEIRO INTEGRATION TESTS ---")
        success, result = self.test(
            "Test Juazeiro certificate",
            "POST",
            "/nfse/juazeiro/test-certificate",
            200,
            data={"company_id": self.company_id}
        )
        
        if success:
            status = result.get("status", "UNKNOWN")
            self.log(f"  Status: {status}", "info")
            if status == "BLOCKED":
                self.log("  ✓ Correctly returned BLOCKED status (no certificate)", "success")

        success, result = self.test(
            "Test Juazeiro WebISS login",
            "POST",
            "/nfse/juazeiro/test-webiss-login",
            200,
            data={"company_id": self.company_id}
        )
        
        if success:
            status = result.get("status", "UNKNOWN")
            self.log(f"  Status: {status}", "info")

        success, result = self.test(
            "Test Juazeiro homolog issue",
            "POST",
            "/nfse/juazeiro/test-homolog-issue",
            200,
            data={"company_id": self.company_id}
        )
        
        if success:
            status = result.get("status", "UNKNOWN")
            self.log(f"  Status: {status}", "info")
            if status == "BLOCKED":
                self.log("  ✓ Correctly returned BLOCKED status (missing credentials)", "success")

        # 11. Test Nacional certificate (expect BLOCKED without certificate)
        print("\n--- EMISSOR NACIONAL INTEGRATION TESTS ---")
        success, result = self.test(
            "Test Nacional certificate",
            "POST",
            "/nfse/nacional/test-certificate",
            200,
            data={"company_id": self.company_id}
        )
        
        if success:
            status = result.get("status", "UNKNOWN")
            self.log(f"  Status: {status}", "info")
            if status == "BLOCKED":
                self.log("  ✓ Correctly returned BLOCKED status (no certificate)", "success")

        success, result = self.test(
            "Query municipal params",
            "GET",
            "/nfse/nacional/municipal-params",
            200,
            params={
                "company_id": self.company_id,
                "city": "2611101",
                "environment": "producao_restrita"
            }
        )
        
        if success:
            status = result.get("status", "UNKNOWN")
            self.log(f"  Status: {status}", "info")

        # 12. Audit logs
        print("\n--- AUDIT TRAIL ---")
        success, audit_data = self.test(
            "List audit logs",
            "GET",
            "/audit-logs",
            200,
            params={"company_id": self.company_id, "limit": 100}
        )
        
        if success and isinstance(audit_data, list):
            self.log(f"  Found {len(audit_data)} audit log entries", "info")
            if len(audit_data) > 0:
                sample = audit_data[0]
                self.log(f"  Sample entry - Provider: {sample.get('provider')}, Action: {sample.get('action')}, Status: {sample.get('status')}", "info")

        self.print_summary()
        return 0 if self.tests_failed == 0 else 1

    def print_summary(self):
        """Print test execution summary"""
        print("\n" + "="*70)
        print("TEST SUMMARY")
        print("="*70)
        print(f"Total tests run: {self.tests_run}")
        print(f"{Colors.GREEN}Passed: {self.tests_passed}{Colors.END}")
        print(f"{Colors.RED}Failed: {self.tests_failed}{Colors.END}")
        
        success_rate = (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0
        print(f"Success rate: {success_rate:.1f}%")
        print("="*70 + "\n")


def main():
    tester = APITester()
    return tester.run_all_tests()


if __name__ == "__main__":
    sys.exit(main())
