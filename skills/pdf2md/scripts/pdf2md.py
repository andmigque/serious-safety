from pathlib import Path

import pymupdf
import pymupdf4llm
import questionary
import typer

app = typer.Typer()

ask_pdf_path = "Path to the input PDF file:"
ask_output_dir = "Directory to write Markdown pages:"
pdf_help = "Input PDF file path."
out_help = "Output directory path."
missing_pdf = "PDF file not found: "
encrypted_pdf = "PDF is encrypted and cannot be converted."
existing_file = "Output file already exists: "
empty_pages_msg = "Empty pages (possibly scanned images): "
done_msg = "Converted pages: "
using_pdf_msg = "Using PDF: "
default_suffix = "_md"
pdf_ext = ".pdf"
page_prefix = "page-"
page_ext = ".md"


# pure functions


def filter_pdfs(entries):
    return sorted(
        entry
        for entry in entries
        if entry.is_file() and entry.suffix.lower() == pdf_ext
    )


def default_output_dir(pdf_path):
    return pdf_path.with_name(pdf_path.stem + default_suffix)


def page_filename(page_number, total_pages):
    width = max(3, len(str(total_pages)))
    padded = str(page_number).zfill(width)
    return page_prefix + padded + page_ext


def build_target_paths(output_dir, total_pages):
    return [
        output_dir / page_filename(page_number, total_pages)
        for page_number in range(1, total_pages + 1)
    ]


# side-effect functions


def choose_pdf_path(pdf_arg):
    if pdf_arg:
        return Path(pdf_arg).expanduser()
    pdfs = filter_pdfs(Path.cwd().iterdir())
    if pdfs:
        typer.echo(using_pdf_msg + pdfs[0].name)
        return pdfs[0]
    return Path(questionary.path(ask_pdf_path).unsafe_ask()).expanduser()


def prompt_paths(pdf_arg, out_arg):
    pdf_path = choose_pdf_path(pdf_arg)
    suggested = str(default_output_dir(pdf_path))
    raw_out = (
        out_arg
        if out_arg
        else questionary.path(
            ask_output_dir, default=suggested, only_directories=True
        ).unsafe_ask()
    )
    return pdf_path, Path(raw_out).expanduser()


def check_targets(targets):
    for target in targets:
        if target.exists():
            raise FileExistsError(existing_file + str(target))


def convert_and_write(pdf_path, output_dir):
    empty = []
    with pymupdf.open(pdf_path) as doc:
        if doc.needs_pass:
            raise ValueError(encrypted_pdf)
        total = len(doc)
        targets = build_target_paths(output_dir, total)
        check_targets(targets)
        output_dir.mkdir(parents=True, exist_ok=True)
        for index, target in enumerate(targets):
            text = pymupdf4llm.to_markdown(doc, pages=[index], use_ocr=False)
            target.write_text(text, encoding="utf-8")
            if not text.strip():
                empty.append(str(index + 1))
            typer.echo(target.name + " (" + str(index + 1) + "/" + str(total) + ")")
    return total, empty


@app.command()
def main(
    pdf_arg: str = typer.Option("", "--pdf", help=pdf_help),
    out_arg: str = typer.Option("", "--out", help=out_help),
):
    pdf_path, output_dir = prompt_paths(pdf_arg, out_arg)
    if not pdf_path.is_file():
        typer.echo(missing_pdf + str(pdf_path), err=True)
        raise typer.Exit(1)
    try:
        total, empty = convert_and_write(pdf_path, output_dir)
    except (ValueError, FileExistsError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1)
    typer.echo(done_msg + str(total))
    if empty:
        typer.echo(empty_pages_msg + ", ".join(empty))


if __name__ == "__main__":
    app()
