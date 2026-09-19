"""
app/services/pyhanko_service.py
Serviço para geração de certificados digitais e aplicação de assinaturas
digitais criptográficas em PDFs utilizando a biblioteca pyHanko (PAdES / ISO 32000).
Suporta carimbo visual com imagem da rubrica/assinatura.
"""

import os
import io
import logging
from datetime import datetime, timedelta, timezone
from PIL import Image

# Cryptography para geração de certificado A1 de teste/instituição
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12

logger = logging.getLogger(__name__)


def generate_self_signed_cert(p12_path: str, passphrase: str, common_name: str = "Estagify Certificadora Digital"):
    """
    Gera um certificado digital X.509 autoassinado A1 e salva em formato PKCS#12 (.p12 / .pfx).
    Utilizado como autoridade/certificado padrão para testes e desenvolvimento do TCC.
    """
    if os.path.exists(p12_path):
        return p12_path

    os.makedirs(os.path.dirname(p12_path), exist_ok=True)

    # 1. Gerar chave privada RSA 2048-bit
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )

    # 2. Criar metadados do certificado
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "BR"),
        x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "SP"),
        x509.NameAttribute(NameOID.LOCALITY_NAME, "Jundiai"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Estagify Sistema de Estagios"),
        x509.NameAttribute(NameOID.COMMON_NAME, common_name),
    ])

    now = datetime.now(timezone.utc)
    cert = x509.CertificateBuilder()\
        .subject_name(subject)\
        .issuer_name(issuer)\
        .public_key(private_key.public_key())\
        .serial_number(x509.random_serial_number())\
        .not_valid_before(now - timedelta(days=1))\
        .not_valid_after(now + timedelta(days=365 * 5))\
        .add_extension(
            x509.BasicConstraints(ca=True, path_length=None), critical=True
        )\
        .sign(private_key, hashes.SHA256())

    # 3. Serializar para PKCS#12 (.p12)
    p12_bytes = pkcs12.serialize_key_and_certificates(
        name=common_name.encode("utf-8"),
        key=private_key,
        cert=cert,
        cas=None,
        encryption_algorithm=serialization.BestAvailableEncryption(passphrase.encode("utf-8"))
    )

    with open(p12_path, "wb") as f:
        f.write(p12_bytes)

    logger.info(f"Certificado digital gerado com sucesso em: {p12_path}")
    return p12_path


def _load_pfx_simple(p12_path: str, passphrase: str):
    """Carrega o assinante SimpleSigner a partir de um arquivo PKCS#12 (.p12/.pfx)."""
    from pyhanko.sign.signers import SimpleSigner

    return SimpleSigner.load_pkcs12(pfx_file=p12_path, passphrase=passphrase.encode("utf-8"))


def get_or_create_signer_cert(cert_folder: str, name: str, role: str, cpf: str = "", passphrase: str = "estagify-secure-pass") -> str:
    """
    Gera/carrega um certificado digital X.509 A1 para um signatário específico (Nome, Papel, CPF).
    """
    clean_name = "".join(c for c in (name or "signer") if c.isalnum() or c in ("_", "-")).strip()
    clean_role = "".join(c for c in (role or "role") if c.isalnum() or c in ("_", "-")).strip()
    filename = f"cert_{clean_role}_{clean_name}.p12".lower()
    p12_path = os.path.join(cert_folder, filename)

    if not os.path.exists(p12_path):
        common_name = f"Estagify - {role}: {name}" + (f" (CPF: {cpf})" if cpf else "")
        generate_self_signed_cert(p12_path, passphrase, common_name=common_name)
    return p12_path


def sign_pdf_with_pyhanko(
    input_pdf_path: str,
    output_pdf_path: str,
    signer_name: str,
    signer_role: str,
    p12_path: str,
    passphrase: str,
    signer_cpf: str = "",
    signature_img_path: str = None,
    page_index: int = 0,
    box_coords: tuple = (50, 50, 250, 120),
    locations: list = None,
) -> str:
    """
    Aplica uma assinatura digital criptográfica em um PDF existente utilizando pyHanko.
    Suporta campos em múltiplas seções/páginas do relatório.
    """
    try:
        from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
        from pyhanko.sign import fields, signers
        from pyhanko.sign.fields import SigFieldSpec
    except ImportError:
        logger.warning("pyHanko não está disponível. Executando fallback de gravação direta.")
        return _fallback_direct_write(input_pdf_path, output_pdf_path)

    os.makedirs(os.path.dirname(output_pdf_path), exist_ok=True)

    if not os.path.exists(p12_path):
        generate_self_signed_cert(p12_path, passphrase)

    signer = _load_pfx_simple(p12_path, passphrase)

    clean_role_id = "".join(c for c in signer_role if c.isalnum()) or "Signer"
    unique_suffix = f"{int(datetime.now().timestamp())}_{os.urandom(2).hex()}"
    base_field_name = f"Sig_{clean_role_id}_{unique_suffix}"

    target_locs = locations or [{"page": page_index, "box": box_coords}]

    with open(input_pdf_path, "rb") as inf:
        w = IncrementalPdfFileWriter(inf)
        total_pages = int(w.root['/Pages']['/Count'])

        stamp_style = None
        if signature_img_path and os.path.exists(signature_img_path):
            try:
                from pyhanko.sign.stamps import TextStamp
                from pyhanko.pdf_utils.images import PdfImage
                stamp_style = TextStamp(
                    writer=w,
                    text_params={
                        "signer": signer_name,
                        "caption": f"Assinado por {signer_name} ({signer_role})\nData: {datetime.now().strftime('%d/%m/%Y %H:%M')}"
                    },
                    background=PdfImage(signature_img_path, writer=w)
                )
            except Exception as e:
                logger.warning(f"Não foi possível carregar carimbo com imagem: {e}")

        first_field_name = None
        for i, loc in enumerate(target_locs):
            pg = loc.get("page", 0)
            if pg < 0:
                pg = total_pages + pg
            if pg >= total_pages:
                pg = total_pages - 1
            if pg < 0:
                pg = 0

            f_name = f"{base_field_name}_{i}"
            if first_field_name is None:
                first_field_name = f_name

            # Se não houver carimbo visual customizado, mantém box=None para assinatura digital
            # em segundo plano, evitando o carimbo roxo redundante padrão do pyHanko
            sig_box = loc.get("box", box_coords) if stamp_style is not None else None

            fields.append_signature_field(
                w,
                sig_field_spec=SigFieldSpec(
                    sig_field_name=f_name,
                    box=sig_box,
                    on_page=pg
                )
            )

        reason_str = f"Assinatura de {signer_role}: {signer_name}"
        if signer_cpf:
            reason_str += f" (CPF: {signer_cpf})"

        meta = signers.PdfSignatureMetadata(
            field_name=first_field_name or base_field_name,
            reason=reason_str,
            location="Sistema Estagify",
        )

        pdf_signer = signers.PdfSigner(
            signature_meta=meta,
            signer=signer,
            stamp_style=stamp_style
        )

        with open(output_pdf_path, "wb") as outf:
            pdf_signer.sign_pdf(w, output=outf)

    logger.info(f"PDF assinado com pyHanko gravado em: {output_pdf_path}")
    return output_pdf_path


def _fallback_direct_write(input_pdf_path: str, output_pdf_path: str) -> str:
    """Fallback caso a biblioteca pyHanko não esteja presente."""
    os.makedirs(os.path.dirname(output_pdf_path), exist_ok=True)
    with open(input_pdf_path, "rb") as src, open(output_pdf_path, "wb") as dst:
        dst.write(src.read())
    return output_pdf_path
