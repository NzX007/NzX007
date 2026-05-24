#!/usr/bin/env python3
"""
Extended Backend Fiscal API Test Suite
Tests all fiscal-specific routes including emission, production protection, etc.
"""

import requests
import sys
from typing import Dict, Any, Optional

BASE_URL = "https://erp-brasil-3.preview.emergentagent.com/api"
TIMEOUT = 20


class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'


class FiscalAPITester:
    def __init__(self):
        self.tests_run = 0
        self.tests_passed = 0
        self.tests_failed = 0
        self.company_id: Optional[str] = None
        self.nota_id: Optional[str] = None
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
             params: Optional[Dict] = None, headers: Optional[Dict] = None) -> tuple[bool, Any]:
        """Execute a single API test"""
        self.tests_run += 1
        url = f"{BASE_URL}{endpoint}"
        
        self.log(f"Testing: {name}", "info")
        
        try:
            req_headers = headers or {}
            if method == "GET":
                response = requests.get(url, params=params, headers=req_headers, timeout=TIMEOUT)
            elif method == "POST":
                response = requests.post(url, json=data, headers=req_headers, timeout=TIMEOUT)
            elif method == "PUT":
                response = requests.put(url, json=data, headers=req_headers, timeout=TIMEOUT)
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
                return False, error_detail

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
        """Execute all fiscal test suites"""
        print("\n" + "="*70)
        print("ERP BRASIL FISCAL - EXTENDED FISCAL API TEST SUITE")
        print("="*70 + "\n")

        # Setup: Create company
        print("\n--- SETUP: CREATE TEST COMPANY ---")
        success, company_data = self.test(
            "Create test company",
            "POST",
            "/companies",
            200,
            data={
                "razao_social": "Empresa Fiscal Test LTDA",
                "cnpj": "98765432000188",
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

        # Test 1: Save credentials via new fiscal route
        print("\n--- FISCAL CREDENTIALS API ---")
        self.test(
            "Save Petrolina credentials (fiscal route)",
            "POST",
            "/fiscal/nfse/configuracoes/credenciais",
            200,
            data={
                "company_id": self.company_id,
                "provider": "PETROLINA_EL",
                "codigo_municipio": "2611101",
                "auth_mode": "LOGIN_SENHA",
                "ambiente_padrao": "HOMOLOGACAO",
                "login_municipal": "test_user_fiscal",
                "senha_municipal": "test_senha_fiscal"
            }
        )

        self.test(
            "Save Juazeiro credentials (fiscal route)",
            "POST",
            "/fiscal/nfse/configuracoes/credenciais",
            200,
            data={
                "company_id": self.company_id,
                "provider": "JUAZEIRO_WEBISS",
                "codigo_municipio": "2918407",
                "auth_mode": "CERTIFICADO_E_LOGIN_SENHA",
                "ambiente_padrao": "HOMOLOGACAO",
                "login_municipal": "test_juazeiro",
                "senha_municipal": "test_senha_jua"
            }
        )

        self.test(
            "Save Nacional credentials (fiscal route)",
            "POST",
            "/fiscal/nfse/configuracoes/credenciais",
            200,
            data={
                "company_id": self.company_id,
                "provider": "NFSE_NACIONAL",
                "codigo_municipio": "0000000",
                "auth_mode": "CERTIFICADO_DIGITAL",
                "ambiente_padrao": "HOMOLOGACAO"
            }
        )

        # Test 2: Get configurations
        print("\n--- RETRIEVE CONFIGURATIONS ---")
        self.test(
            "Get NFS-e configs (fiscal route)",
            "GET",
            f"/fiscal/nfse/configuracoes/{self.company_id}",
            200
        )

        # Test 3: Test connection/login/certificate endpoints
        print("\n--- FISCAL TEST ENDPOINTS ---")
        success, result = self.test(
            "Test Petrolina connection (fiscal route)",
            "POST",
            "/fiscal/nfse/testar-conexao",
            200,
            data={
                "company_id": self.company_id,
                "provider": "PETROLINA_EL",
                "codigo_municipio": "2611101",
                "ambiente": "HOMOLOGACAO"
            }
        )
        if success:
            self.log(f"  Status: {result.get('status')}, Message: {result.get('message')}", "info")

        success, result = self.test(
            "Test Petrolina login (fiscal route)",
            "POST",
            "/fiscal/nfse/testar-login",
            200,
            data={
                "company_id": self.company_id,
                "provider": "PETROLINA_EL",
                "codigo_municipio": "2611101",
                "ambiente": "HOMOLOGACAO"
            }
        )
        if success:
            self.log(f"  Status: {result.get('status')}, Message: {result.get('message')}", "info")

        success, result = self.test(
            "Test Juazeiro certificate (fiscal route)",
            "POST",
            "/fiscal/nfse/testar-certificado",
            200,
            data={
                "company_id": self.company_id,
                "provider": "JUAZEIRO_WEBISS",
                "codigo_municipio": "2918407",
                "ambiente": "HOMOLOGACAO"
            }
        )
        if success:
            self.log(f"  Status: {result.get('status')}, Message: {result.get('message')}", "info")
            if result.get('status') == 'BLOCKED':
                self.log("  ✓ Correctly blocked without certificate", "success")

        success, result = self.test(
            "Test Nacional certificate (fiscal route)",
            "POST",
            "/fiscal/nfse/testar-certificado",
            200,
            data={
                "company_id": self.company_id,
                "provider": "NFSE_NACIONAL",
                "codigo_municipio": "0000000",
                "ambiente": "HOMOLOGACAO"
            }
        )
        if success:
            self.log(f"  Status: {result.get('status')}, Message: {result.get('message')}", "info")
            if result.get('status') == 'BLOCKED':
                self.log("  ✓ Correctly blocked without certificate", "success")

        # Test 4: Emission in HOMOLOGACAO (should work but may fail without real credentials)
        print("\n--- FISCAL EMISSION (HOMOLOGACAO) ---")
        success, emission_result = self.test(
            "Emit NFS-e in HOMOLOGACAO",
            "POST",
            "/fiscal/nfse/emitir",
            400,  # Expect 400 because we don't have real credentials
            data={
                "company_id": self.company_id,
                "modo_emissao": "MUNICIPAL",
                "ambiente": "HOMOLOGACAO",
                "codigo_municipio": "2611101",
                "tomador_nome": "Cliente Teste",
                "tomador_documento": "12345678901",
                "tomador_endereco": "Rua Teste, 123",
                "tomador_municipio_codigo": "2611101",
                "tomador_uf": "PE",
                "codigo_servico_municipal": "01.01",
                "discriminacao_servico": "Serviço de teste fiscal",
                "valor_servico": 100.00,
                "aliquota_iss": 2.5,
                "iss_retido": False,
                "retencao_ir": 0,
                "retencao_csll": 0,
                "retencao_pis": 0,
                "retencao_cofins": 0,
                "serie_rps": "UNICA",
                "numero_rps": "12345",
                "optante_simples_nacional": True,
                "incentivador_cultural": False
            }
        )
        
        if success and emission_result.get("nota"):
            self.nota_id = emission_result["nota"]["id"]
            self.log(f"  Nota ID: {self.nota_id}", "info")

        # Test 5: Production protection - should be BLOCKED
        print("\n--- PRODUCTION PROTECTION TEST ---")
        success, prod_result = self.test(
            "Attempt emission in PRODUCAO (should be blocked)",
            "POST",
            "/fiscal/nfse/emitir",
            400,  # Expect 400 because production is blocked
            data={
                "company_id": self.company_id,
                "modo_emissao": "MUNICIPAL",
                "ambiente": "PRODUCAO",
                "codigo_municipio": "2611101",
                "tomador_nome": "Cliente Teste",
                "tomador_documento": "12345678901",
                "tomador_endereco": "Rua Teste, 123",
                "tomador_municipio_codigo": "2611101",
                "tomador_uf": "PE",
                "codigo_servico_municipal": "01.01",
                "discriminacao_servico": "Serviço de teste fiscal",
                "valor_servico": 100.00,
                "aliquota_iss": 2.5,
                "iss_retido": False,
                "retencao_ir": 0,
                "retencao_csll": 0,
                "retencao_pis": 0,
                "retencao_cofins": 0,
                "serie_rps": "UNICA",
                "numero_rps": "12346",
                "optante_simples_nacional": True,
                "incentivador_cultural": False
            }
        )
        
        if success:
            error_msg = prod_result.get("detail", "")
            if "bloqueada" in error_msg.lower() or "blocked" in error_msg.lower():
                self.log("  ✓ Production correctly blocked", "success")
            else:
                self.log(f"  Error message: {error_msg}", "info")

        # Test 6: Homologação validation
        print("\n--- HOMOLOGAÇÃO VALIDATION ---")
        self.test(
            "Mark homologação as validated",
            "POST",
            "/fiscal/nfse/homologacao/validar",
            200,
            data={
                "company_id": self.company_id,
                "aprovado": True
            },
            headers={"x-user-role": "ADMIN", "x-user-email": "admin@test.com"}
        )

        # Test 7: Production activation (should still fail without confirmation text)
        print("\n--- PRODUCTION ACTIVATION ---")
        self.test(
            "Attempt production activation (wrong confirmation)",
            "POST",
            "/fiscal/nfse/ativar-producao",
            400,
            data={
                "company_id": self.company_id,
                "confirmation_text": "WRONG TEXT"
            },
            headers={"x-user-role": "ADMIN", "x-user-email": "admin@test.com"}
        )

        self.test(
            "Activate production (correct confirmation)",
            "POST",
            "/fiscal/nfse/ativar-producao",
            200,
            data={
                "company_id": self.company_id,
                "confirmation_text": "CONFIRMO EMISSÃO EM PRODUÇÃO"
            },
            headers={"x-user-role": "ADMIN", "x-user-email": "admin@test.com"}
        )

        # Test 8: List notas
        print("\n--- FISCAL NOTES LISTING ---")
        success, notas = self.test(
            "List NFS-e notes",
            "GET",
            "/fiscal/nfse/notas",
            200,
            params={"company_id": self.company_id, "limit": 100}
        )
        
        if success and isinstance(notas, list):
            self.log(f"  Found {len(notas)} notes", "info")
            if len(notas) > 0:
                self.nota_id = notas[0]["id"]
                self.log(f"  Using nota_id: {self.nota_id}", "info")

        # Test 9: Query/Cancel/XML operations (if we have a nota_id)
        if self.nota_id:
            print("\n--- FISCAL NOTE OPERATIONS ---")
            
            self.test(
                "Query NFS-e",
                "GET",
                f"/fiscal/nfse/{self.nota_id}/consultar",
                200
            )

            self.test(
                "Cancel NFS-e",
                "POST",
                f"/fiscal/nfse/{self.nota_id}/cancelar",
                200,
                data={"motivo": "Teste de cancelamento"}
            )

            # XML downloads - expect 404 if no XML exists
            self.test(
                "Download XML envio",
                "GET",
                f"/fiscal/nfse/{self.nota_id}/xml-envio",
                404  # May be 404 if emission failed
            )

            self.test(
                "Download XML retorno",
                "GET",
                f"/fiscal/nfse/{self.nota_id}/xml-retorno",
                404  # May be 404 if emission failed
            )

        # Test 10: Fiscal logs
        print("\n--- FISCAL LOGS ---")
        success, logs = self.test(
            "List fiscal logs",
            "GET",
            "/fiscal/logs",
            200,
            params={"company_id": self.company_id, "limit": 100}
        )
        
        if success and isinstance(logs, list):
            self.log(f"  Found {len(logs)} fiscal log entries", "info")
            if len(logs) > 0:
                sample = logs[0]
                self.log(f"  Sample: Provider={sample.get('provider')}, Operation={sample.get('operacao')}, Success={sample.get('sucesso')}", "info")
                
                # Check for credential leakage
                payload_str = str(sample.get('request_json', {}))
                if 'senha' in payload_str.lower() and '***' not in payload_str:
                    self.log("  ⚠ WARNING: Possible credential leakage in logs!", "warning")
                else:
                    self.log("  ✓ Credentials properly redacted in logs", "success")

        self.print_summary()
        return 0 if self.tests_failed == 0 else 1

    def print_summary(self):
        """Print test execution summary"""
        print("\n" + "="*70)
        print("FISCAL TEST SUMMARY")
        print("="*70)
        print(f"Total tests run: {self.tests_run}")
        print(f"{Colors.GREEN}Passed: {self.tests_passed}{Colors.END}")
        print(f"{Colors.RED}Failed: {self.tests_failed}{Colors.END}")
        
        success_rate = (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0
        print(f"Success rate: {success_rate:.1f}%")
        print("="*70 + "\n")


def main():
    tester = FiscalAPITester()
    return tester.run_all_tests()


if __name__ == "__main__":
    sys.exit(main())
