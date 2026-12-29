#!/usr/bin/env python3
"""Extrai o texto de PDFs e imagens para busca com buscar_texto.py.

Usa o que houver no computador:
  - pdftotext (pacote poppler), em qualquer sistema, para PDF com texto;
  - no Mac, o leitor do próprio sistema, sem instalar nada.
Com --ocr (ou quando a entrada for imagem: JPG, PNG, TIF, WebP, HEIC):
  - no Mac, usa o leitor do sistema com as ferramentas de desenvolvimento;
  - em Linux e Windows, usa ocrmypdf (para PDF) ou tesseract (para imagem).

Uso:
  python3 pdf_texto.py livro.pdf livro.txt
  python3 pdf_texto.py livro.pdf livro.txt --de 10 --ate 40
  python3 pdf_texto.py livro.pdf livro.txt --ocr --sem-cortar
  python3 pdf_texto.py certidao.jpg certidao.txt
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

AQUI = Path(__file__).resolve().parent
IMAGENS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp", ".heic", ".bmp"}
OCR_PULADO = re.compile(r"^\s*\[OCR skipped on page\(s\)\s+([\d,\s-]+)\]\s*$")
JXA = (
    """\n"""
    """ObjC.import('PDFKit');\n"""
    """function run(a) {\n"""
    """  var d = $.PDFDocument.alloc.initWithURL($.NSURL."""
    """fileURLWithPath(a[0]));\n"""
    """  if (d.isNil()) throw new Error('o Mac nao conseguiu """
    """abrir este PDF');\n"""
    """  var de = a[2] ? Math.max(1, parseInt(a[2], 10)) : 1;\n"""
    """  var ate = a[3] ? Math.min(d.pageCount, parseInt(a[3], """
    """10)) : d.pageCount;\n"""
    """  var o = [];\n"""
    """  for (var i = de - 1; i < ate; i++) { var s = d."""
    """pageAtIndex(i).string; o.push(s.isNil() ? '' : ObjC."""
    """unwrap(s)); }\n"""
    """  $(o.join('\\n\\f\\n')).writeToFileAtomicallyEncodingError"""
    """($(a[1]), true, 4, null);\n"""
    """}\n"""
)


def rodar(comando: Sequence[str], timeout: float | None = None) -> None:
    """Executa um programa de extração e mostra os avisos do Swift.

    Args:
        comando: Executável seguido dos argumentos, em itens separados.
        timeout: Limite em segundos ou None para aguardar sem limite.

    Raises:
        SystemExit: Se o programa exceder o prazo ou indicar falha.
    """
    try:
        r = subprocess.run(
            comando,
            capture_output=True,
            check=False,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        sys.exit(
            f"Tempo esgotado ({timeout}s) ao rodar "
            f"{comando[0]}. Use --de/--ate ou aumente "
            "--timeout."
        )
    if r.returncode:
        sys.exit(f"Não deu certo: {(r.stderr or r.stdout).strip()[-400:]}")
    if r.stderr.strip() and comando[0] == "swift":
        print("AVISO:", r.stderr.strip()[-300:])


def contar_paginas_pdf(entrada: str | Path) -> int | None:
    """Consulta o total de páginas com pdfinfo, qpdf ou o próprio PDF.

    Args:
        entrada: Caminho do PDF.

    Returns:
        Número de páginas ou None quando não foi possível obtê-lo. Sem os
        utilitários externos, usa a maior contagem encontrada no arquivo.
    """
    if shutil.which("pdfinfo") is not None:
        r = subprocess.run(
            ["pdfinfo", str(entrada)],
            capture_output=True,
            check=False,
            encoding="utf-8",
            errors="replace",
        )
        if r.returncode == 0:
            m = re.search(r"(?m)^Pages:\s*(\d+)", r.stdout)
            if m:
                return int(m.group(1))
    if shutil.which("qpdf") is not None:
        r = subprocess.run(
            ["qpdf", "--show-npages", str(entrada)],
            capture_output=True,
            check=False,
            encoding="utf-8",
            errors="replace",
        )
        if r.returncode == 0 and r.stdout.strip().isdigit():
            return int(r.stdout.strip())
    try:
        bruto = Path(entrada).read_bytes()
    except OSError:
        return None
    contagens = [
        int(m.group(1) or m.group(2))
        for m in re.finditer(
            rb"/Type\s*/Pages\b[^>]*?/Count\s+(\d+)|/Count\s+(\d+)[^>]*?/Type\s*/Pages\b",
            bruto,
            re.DOTALL,
        )
    ]
    return max(contagens) if contagens else None


def montar_comando_ocr(
    entrada: Path,
    saida: Path,
    args: argparse.Namespace,
    mac: bool,
    tmp: str | Path | None = None,
) -> list[str]:
    """Prepara o comando de reconhecimento de texto sem executá-lo.

    Args:
        entrada: Caminho da imagem ou do PDF.
        saida: Caminho de destino do texto.
        args: Opções de leitura, recorte e intervalo de páginas.
        mac: Indica se o leitor do macOS pode ser usado.
        tmp: Pasta temporária para o PDF gerado pelo OCRmyPDF.

    Returns:
        Lista com o executável e seus argumentos.

    Raises:
        ValueError: Se o OCRmyPDF precisar de uma pasta e tmp for None.
        SystemExit: Se faltar um leitor ou não for possível determinar
            um intervalo válido para o OCRmyPDF.
    """
    eh_imagem = entrada.suffix.lower() in IMAGENS
    if mac and shutil.which("swift") is not None:
        cmd = ["swift", str(AQUI / "ocr_mac.swift"), str(entrada), str(saida)]
        if args.rapido:
            cmd.append("rapido")
        if args.sem_cortar:
            cmd.append("--sem-cortar")
        if args.de is not None:
            cmd += ["--de", str(args.de)]
        if args.ate is not None:
            cmd += ["--ate", str(args.ate)]
        return cmd
    if eh_imagem:
        if shutil.which("tesseract") is not None:
            return [
                "tesseract",
                str(entrada),
                str(saida.with_suffix(""))
                if saida.suffix == ".txt"
                else str(saida),
                "-l",
                "por",
            ]
        sys.exit(
            "Para ler foto: no Mac, rode xcode-select "
            "--install; nos outros, instale o tesseract com "
            "o idioma por"
        )
    if shutil.which("ocrmypdf") is not None:
        cmd = ["ocrmypdf", "--force-ocr", "-l", "por"]
        if args.de is not None or args.ate is not None:
            de = args.de or 1
            ate = args.ate
            if ate is None:
                ate = contar_paginas_pdf(entrada)
                if ate is None:
                    sys.exit(
                        "Não consegui descobrir o total de "
                        "páginas do PDF para --ocr só com "
                        "--de. Informe também --ate (ou "
                        "instale pdfinfo/qpdf)."
                    )
                if de > ate:
                    sys.exit(
                        f"--de ({de}) é maior que o total de "
                        f"páginas do PDF ({ate})"
                    )
            cmd += ["--pages", f"{de}-{ate}"]
        if tmp is None:
            raise ValueError("O OCR do PDF precisa de uma pasta temporária.")
        cmd += [
            "--sidecar",
            str(saida),
            str(entrada),
            str(Path(tmp) / "x.pdf"),
        ]
        return cmd
    sys.exit(
        "Para ler foto: no Mac, rode xcode-select --install;"
        " nos outros, instale o ocrmypdf com o idioma por"
    )


def marcar_paginas(
    saida: Path, pagina_inicial: int = 1, de_ocrmypdf: bool = False
) -> None:
    """Regrava o arquivo com marcadores de página como "=== p12".

    Args:
        saida: Caminho do texto a atualizar em UTF-8.
        pagina_inicial: Número do primeiro bloco na contagem sequencial.
        de_ocrmypdf: Permite usar os avisos do OCRmyPDF sobre páginas
            omitidas para retomar a numeração original.
    """
    texto = saida.read_text("utf-8", errors="replace")
    partes = texto.split("\f")
    if len(partes) > 1 and not partes[-1].strip():
        partes = partes[:-1]
    if de_ocrmypdf and any(OCR_PULADO.match(p) for p in partes):
        pag = 1
        blocos = []
        for corpo in partes:
            m = OCR_PULADO.match(corpo)
            if m:
                nums = re.findall(r"\d+", m.group(1))
                if nums:
                    pag = int(nums[-1]) + 1
                continue
            blocos.append(f"=== p{pag}\n{corpo.strip()}\n")
            pag += 1
    else:
        blocos = [
            f"=== p{pagina_inicial + i}\n{corpo.strip()}\n"
            for i, corpo in enumerate(partes)
        ]
    saida.write_text("\n".join(blocos), "utf-8")


def main(argv: Sequence[str] | None = None) -> None:
    """Extrai o texto do documento conforme as opções do comando.

    Args:
        argv: Argumentos sem o nome do programa ou None para usar sys.argv.
    """
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument(
        "pdf", help="arquivo PDF ou imagem (JPG, PNG, TIF, WebP, HEIC)"
    )
    ap.add_argument("saida", help="arquivo .txt de saída")
    ap.add_argument(
        "--ocr", action="store_true", help="lê a imagem das páginas (demora)"
    )
    ap.add_argument(
        "--rapido",
        action="store_true",
        help="no Mac, --ocr em segundos, com mais erro",
    )
    ap.add_argument(
        "--sem-cortar",
        action="store_true",
        help="não divide página deitada ao meio no OCR do Mac",
    )
    ap.add_argument(
        "--de",
        type=int,
        default=None,
        help="primeira página a ler (1 em diante)",
    )
    ap.add_argument(
        "--ate", type=int, default=None, help="última página a ler"
    )
    ap.add_argument(
        "--timeout", type=int, default=None, help="tempo máximo em segundos"
    )
    args = ap.parse_args(argv)
    if args.de is not None and args.de < 1:
        sys.exit("--de precisa ser 1 ou maior")
    if args.ate is not None and args.ate < 1:
        sys.exit("--ate precisa ser 1 ou maior")
    if args.de is not None and args.ate is not None and args.ate < args.de:
        sys.exit("--ate não pode ser menor que --de")
    entrada, saida = Path(args.pdf).resolve(), Path(args.saida).resolve()
    if not entrada.is_file():
        sys.exit(f"Não achei {entrada}")
    if saida == entrada:
        sys.exit("A saída não pode ser o próprio arquivo de entrada")
    mac = sys.platform == "darwin"
    eh_imagem = entrada.suffix.lower() in IMAGENS

    usou_ocrmypdf = False
    if args.ocr or eh_imagem:
        with tempfile.TemporaryDirectory() as t:
            cmd = montar_comando_ocr(entrada, saida, args, mac, t)
            usou_ocrmypdf = cmd[0] == "ocrmypdf"
            if cmd[0] == "tesseract" and saida.suffix != ".txt":
                # tesseract sempre acrescenta .txt ao prefixo de saída
                prefixo = Path(t) / "ocr"
                cmd[2] = str(prefixo)
                rodar(cmd, args.timeout)
                saida.write_text(
                    prefixo.with_suffix(".txt").read_text(
                        "utf-8", errors="replace"
                    ),
                    "utf-8",
                )
            else:
                rodar(cmd, args.timeout)
    elif shutil.which("pdftotext") is not None:
        cmd = ["pdftotext", "-enc", "UTF-8"]
        if args.de is not None:
            cmd += ["-f", str(args.de)]
        if args.ate is not None:
            cmd += ["-l", str(args.ate)]
        cmd += [str(entrada), str(saida)]
        rodar(cmd, args.timeout)
    elif mac:
        rodar(
            [
                "osascript",
                "-l",
                "JavaScript",
                "-e",
                JXA,
                str(entrada),
                str(saida),
                str(args.de or ""),
                str(args.ate or ""),
            ],
            args.timeout,
        )
    else:
        sys.exit(
            "Instale o pdftotext (pacote poppler-utils no "
            "Linux, poppler no Windows)"
        )

    if not eh_imagem:
        if usou_ocrmypdf and (
            args.de is not None
            or args.ate is not None
            or "[OCR skipped on page(s)"
            in saida.read_text("utf-8", errors="replace")
        ):
            marcar_paginas(saida, args.de or 1, de_ocrmypdf=True)
        elif args.de is not None and args.de > 1:
            marcar_paginas(saida, args.de)

    texto = saida.read_text("utf-8", errors="replace")
    if texto.startswith("=== p"):
        paginas = len(
            [ln for ln in texto.splitlines() if ln.startswith("=== p")]
        )
    else:
        paginas = max(1, len(texto.rstrip("\n").rstrip("\f").split("\f")))
    letras = len("".join(texto.split()))
    print(f"{paginas} páginas, {letras} letras em {saida}")
    if not (args.ocr or eh_imagem) and letras < 50 * paginas:
        print(
            "Quase sem texto: este PDF deve ser foto. Rode de novo com --ocr"
        )


if __name__ == "__main__":
    from saida import acentos

    acentos()
    main()
