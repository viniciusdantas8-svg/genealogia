"""Testa a verificação de links com um servidor local."""

import http.server
import ssl
import sys
import tempfile
import threading
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ferramentas"))
import verificar_links


class _Handler(http.server.BaseHTTPRequestHandler):
    # typing.override só existe a partir do Python 3.12.
    def log_message(self, format: str, *args: object) -> None:  # ty: ignore[missing-override-decorator]
        pass

    def do_HEAD(self) -> None:
        if self.path == "/ok":
            self.send_response(200)
        elif self.path in ("/so-get", "/com-cdn", "/cloudflare-200"):
            self.send_response(405)
        elif self.path == "/head-404":
            self.send_response(404)
        elif self.path == "/s%C3%A3o-paulo":
            self.send_response(200)
        elif self.path == "/waf":
            self.send_response(403)
        elif self.path == "/sumiu":
            self.send_response(404)
        else:
            self.send_response(503)
        self.end_headers()

    def do_GET(self) -> None:
        if self.path in ("/so-get", "/head-404", "/s%C3%A3o-paulo"):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"<html><body>Conteudo normal</body></html>")
        elif self.path == "/waf":
            self.send_response(403)
            self.end_headers()
            self.wfile.write(
                b"<html><body>Pardon Our Interruption</body></html>"
            )
        elif self.path == "/waf-200":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(
                b"<html><body>Please verify you are human</body></html>"
            )
        elif self.path == "/com-cdn":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(
                b'<html><head><script src="https://cdnjs.cloudflare.com/ajax/libs/popper.min.js"></script>'
                b'<script src="https://www.google.com/recaptcha/api.js"></script></head><body>Censos</body></html>'
            )
        elif self.path == "/cloudflare-200":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(
                b"<html><head><title>Attention Required! "
                b"| Cloudflare</title></head></html>"
            )
        elif self.path == "/erro503":
            self.send_response(503)
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()


class VerificarLinks(unittest.TestCase):
    @classmethod
    # typing.override só existe a partir do Python 3.12.
    def setUpClass(cls) -> None:  # ty: ignore[missing-override-decorator]
        cls.srv = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
        cls.port = cls.srv.server_address[1]
        cls.thread = threading.Thread(
            target=cls.srv.serve_forever, daemon=True
        )
        cls.thread.start()

    @classmethod
    # typing.override só existe a partir do Python 3.12.
    def tearDownClass(cls) -> None:  # ty: ignore[missing-override-decorator]
        cls.srv.shutdown()
        cls.srv.server_close()

    def test_extrair_urls_ignora_codigo_exemplos_e_placeholders(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "guia.md"
            p.write_text(
                "Veja [bom](https://arquivo.org/ok) e "
                "[Recife](https://pt.wikipedia."
                "org/wiki/Recife_(Pernambuco)).\n"
                "**Em negrito: [este](https://arquivo."
                "org/negrito)** e *[este](https://arquivo."
                "org/italico).*\n"
                "Exemplo: https://exemplo.com/x e "
                "`https://ignorar.org/inline`.\n"
                "```\nhttps://ignorar.org/bloco\n```\n"
                "Modelo: https://site.org/?q=NOME\n",
                "utf-8",
            )
            urls = verificar_links.extrair_urls([p], raiz=Path(t))
            self.assertEqual(
                sorted(urls.keys()),
                [
                    "https://arquivo.org/italico",
                    "https://arquivo.org/negrito",
                    "https://arquivo.org/ok",
                    "https://pt.wikipedia.org/wiki/Recife_(Pernambuco)",
                ],
            )

    def test_classifica_respostas_http_reais(self) -> None:
        base = f"http://127.0.0.1:{self.port}"
        self.assertEqual(
            verificar_links.testar_url(base + "/ok", timeout=5)[0], "ok"
        )
        self.assertEqual(
            verificar_links.testar_url(base + "/so-get", timeout=5)[0], "ok"
        )
        self.assertEqual(
            verificar_links.testar_url(base + "/head-404", timeout=5)[0], "ok"
        )
        self.assertEqual(
            verificar_links.testar_url(base + "/são-paulo", timeout=5)[0], "ok"
        )
        self.assertEqual(
            verificar_links.testar_url(base + "/waf", timeout=5)[0],
            "bloqueado",
        )
        # Aviso da Cloudflare é bloqueio; página normal que só carrega um
        # arquivo de lá não é
        self.assertEqual(
            verificar_links.testar_url(base + "/cloudflare-200", timeout=5)[0],
            "bloqueado",
        )
        self.assertEqual(
            verificar_links.testar_url(base + "/com-cdn", timeout=5)[0], "ok"
        )
        self.assertEqual(
            verificar_links.testar_url(base + "/sumiu", timeout=5)[0],
            "quebrado",
        )
        self.assertEqual(
            verificar_links.testar_url(base + "/erro503", timeout=5)[0],
            "instavel",
        )

    def test_ssl_e_classificado_como_instavel_e_saida_incremental(
        self,
    ) -> None:
        self.assertEqual(
            verificar_links._classificar_erro(
                urllib.error.URLError(ssl.SSLError("cert"))
            )[0],
            "instavel",
        )
        self.assertEqual(
            verificar_links._classificar_erro(ssl.SSLError("cert"))[0],
            "instavel",
        )
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "g.md"
            p.write_text("https://a.org/1\nhttps://b.org/2\n", "utf-8")
            parciais = []
            res = verificar_links.verificar(
                [p],
                pausa=0,
                raiz=Path(t),
                testador=lambda u, timeout=5: ("ok", "HTTP 200"),
                paralelo=2,
                ao_terminar=lambda r: parciais.append(len(r)),
            )
            self.assertEqual(len(res), 2)
            self.assertEqual(parciais, [1, 2])

    def test_relatorio_markdown(self) -> None:
        md = verificar_links.formatar_markdown(
            [
                {
                    "url": "https://a.org",
                    "situacao": "ok",
                    "detalhe": "HTTP 200",
                    "arquivos": ["fontes/a.md"],
                },
                {
                    "url": "https://b.org",
                    "situacao": "quebrado",
                    "detalhe": "HTTP 404",
                    "arquivos": ["fontes/b.md"],
                },
                {
                    "url": "https://c.org",
                    "situacao": "bloqueado",
                    "detalhe": "HTTP 403",
                    "arquivos": ["fontes/c.md"],
                },
            ]
        )
        self.assertIn("Total: 3 URLs únicas", md)
        self.assertIn("## Quebrados (1)", md)
        self.assertIn("https://b.org", md)


if __name__ == "__main__":
    unittest.main()
