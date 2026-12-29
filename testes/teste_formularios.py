"""Os formulários de issue abrem no GitHub?

Vírgula sem aspas dentro de { } vira um campo que não existe. O GitHub recusa o
formulário inteiro, e o link pronto abre uma issue em branco, só com o título.
"""

import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / ".github" / "ISSUE_TEMPLATE"
CAMPOS = {
    "label",
    "description",
    "placeholder",
    "value",
    "options",
    "required",
    "render",
    "multiple",
    "default",
}


def chaves_estranhas(texto: str) -> list[str]:
    """O que está dentro de { } e o GitHub não aceita como campo."""
    ruins = []
    for dentro in re.findall(r"\{(.*)\}", texto):
        limpo = re.sub(r'"(?:\\.|[^"\\])*"|\[[^\]]*\]', "x", dentro)
        for parte in limpo.split(","):
            chave = parte.partition(":")[0].strip()
            if ":" not in parte or chave not in CAMPOS:
                ruins.append(parte.strip())
    return ruins


class Formularios(unittest.TestCase):
    def test_todo_campo_existe_no_github(self) -> None:
        formularios = sorted(PASTA.glob("[0-9]*.yml"))
        self.assertTrue(formularios)
        for f in formularios:
            self.assertEqual(
                chaves_estranhas(f.read_text("utf-8")), [], f.name
            )

    def test_pega_virgula_sem_aspas(self) -> None:
        self.assertEqual(
            chaves_estranhas(
                "attributes: { label: O que fazer, passo a passo }"
            ),
            ["passo a passo"],
        )
        self.assertEqual(
            chaves_estranhas(
                'attributes: { label: "O que fazer, passo a passo" }'
            ),
            [],
        )
        self.assertEqual(
            chaves_estranhas(
                "attributes: { label: Testou?, options: "
                '["Sim, pesquisei", "Não"] }'
            ),
            [],
        )

    def test_link_pronto_usa_campos_que_existem(self) -> None:
        roteiro = (RAIZ / ".claude/skills/contribuir/SKILL.md").read_text(
            "utf-8"
        )
        links = re.findall(r"issues/new\?template=([\w.-]+)&([^`]+)`", roteiro)
        self.assertEqual(len(links), 2)
        for arquivo, resto in links:
            texto = (PASTA / arquivo).read_text("utf-8")
            ids = set(re.findall(r"(?m)^    id: (\w+)$", texto))
            usados = set(re.findall(r"(\w+)=", resto)) - {"title"}
            self.assertEqual(usados - ids, set(), arquivo)
            blocos = re.split(r"(?m)^  - type: ", texto)
            livres = set()
            for bloco in blocos:
                if "required: true" in bloco and not bloco.startswith(
                    "dropdown"
                ):
                    campo = re.search(r"id: (\w+)", bloco)
                    if campo is None:
                        self.fail(
                            f"Campo obrigatório sem identificador em {arquivo}"
                        )
                    livres.add(campo.group(1))
            self.assertEqual(livres - usados, set(), arquivo)


if __name__ == "__main__":
    unittest.main()
