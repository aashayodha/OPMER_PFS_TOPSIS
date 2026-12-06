# Registro do OPMER PFS-TOPSIS 2.2.0 no INPI

Pacote para o pedido de registro de programa de computador (Lei nº 9.609/1998), feito pelo
formulário eletrônico **e-Software** do INPI.

| Arquivo | Para que serve |
|---|---|
| `OPMER_PFS_TOPSIS_v2.2.0_codigo_fonte.zip` | Código-fonte da versão 2.2.0 (etiqueta `v2.2.0` do Git). **É este arquivo que o resumo hash identifica: guarde-o sem nenhuma alteração.** |
| `OPMER_PFS_TOPSIS_v2.2.0_codigo_fonte.zip.sha512` | Resumo hash SHA-512 do ZIP (o que vai no formulário). |
| `OPMER_PFS_TOPSIS_v2.2.0_codigo_fonte.zip.sha256` | Resumo SHA-256 do mesmo ZIP, caso o formulário não ofereça SHA-512. |
| `Descricao_tecnica_OPMER_v2.2.0.docx` | Descrição técnica do programa, para a AGIR/UFF e para os arquivos dos autores. |

O INPI **não recebe o código**: recebe apenas o resumo hash. O titular guarda o ZIP e, se houver
disputa, prova a autoria apresentando o arquivo que gera exatamente esse resumo.

## Resumo hash (SHA-512)

```
ea127890042bb6882f7a97c6dc3cb77c8421a11977438ce122467ff86518cb61867e587be9de28e5ba80a1148a57eccc7228a92681ca51e7737089b6b680ce2d
```

SHA-256 (alternativa): `6c6a04c5d1be1134b1cb1c81b03c8f4f04d1afad6aa963ef2825814eb4319802`

### Conferir o resumo

No Mac ou no Linux, dentro desta pasta:

```bash
shasum -a 512 -c OPMER_PFS_TOPSIS_v2.2.0_codigo_fonte.zip.sha512
```

No Windows (PowerShell): `Get-FileHash OPMER_PFS_TOPSIS_v2.2.0_codigo_fonte.zip -Algorithm SHA512`.

O ZIP pode ser refeito a partir do repositório, com o mesmo resumo:

```bash
git archive --format=zip --prefix=OPMER_PFS_TOPSIS-2.2.0/ v2.2.0 -- . ':(exclude)docs/artigo' | shasum -a 512
```

O ZIP contém todo o repositório na versão 2.2.0 (programa, testes, análises, tutorial e
documentação), exceto a pasta `docs/artigo` (manuscrito e figuras do artigo).

## Passo a passo no INPI

1. **GRU** (código 730, R$ 210,00): já paga em 06/12/2026, em nome de Antonio Sergio da Silva. O
   número da GRU está no comprovante (guardado fora do repositório).
2. **Declaração de Veracidade (DV)**: baixe-a no sistema da GRU e assine-a digitalmente.
   - A assinatura precisa ser de **certificado digital qualificado ICP-Brasil** (e-CPF) de quem pagou
     a GRU. **A assinatura gov.br não é aceita.**
   - Se o titular for pessoa jurídica (por exemplo, a UFF), a assinatura deve ser com o e-CNPJ dela.
3. **Formulário e-Software**: entre em <https://gru.inpi.gov.br/peticionamentoeletronico/> com o
   mesmo login da GRU, informe o número da GRU e preencha os campos abaixo.
4. **Anexe a DV assinada** e clique em Avançar. Anote o número do processo gerado.
5. **Acompanhe** o pedido na Revista da Propriedade Industrial (RPI). O certificado é emitido
   eletronicamente.

## Dados para o formulário

| Campo | Valor sugerido |
|---|---|
| Titular(es) | Antonio Sergio da Silva (pessoa física, quem pagou a GRU). Inclua outros titulares (por exemplo, a UFF) se a AGIR/UFF assim exigir: o formulário permite vários. |
| Autores | Antonio Sergio da Silva; Marcos dos Santos; Carlos Francisco Simões Gomes (nacionalidade, CPF, qualificação e endereço de cada um, preenchidos no formulário). |
| Título | OPMER PFS-TOPSIS: triagem no pronto-atendimento por sinais vitais e nível de consciência |
| Data de criação | **A confirmar pelos autores**: data em que a primeira versão do programa ficou pronta (2025). |
| Data de publicação | **A confirmar pelos autores**: primeira vez que o programa ficou acessível ao público (versão Streamlit de 2025, se foi pública; senão, 03/12/2026, versão 2.1.0 no GitHub e no PythonAnywhere). A proteção conta 50 anos a partir de 1º de janeiro do ano seguinte à publicação. |
| Linguagem | Python (principal). Adicione também HTML, CSS e JavaScript, se a lista oferecer. |
| Campo de aplicação | Pesquise por "Saúde" / "Medicina" (atendimento de emergência e triagem). |
| Tipo de programa | Pesquise por "Aplicativo" e por "Apoio à decisão" / "Sistema de apoio à decisão". |
| Algoritmo hash | SHA-512 (se não houver, SHA-256 com o resumo alternativo acima). |
| Resumo digital hash | o resumo SHA-512 acima, copiado sem espaços. |
| Derivação autorizada | Não marcar (o programa não deriva de programa de terceiros). |

## Cuidados

- **Não altere o ZIP**, nem o renomeie dentro de outro ZIP: qualquer mudança muda o resumo.
  Guarde cópias em mais de um lugar (repositório no GitHub, nuvem, pen drive).
- O registro não muda a licença: o código continua aberto sob a licença MIT.
- O comprovante da GRU e a DV assinada contêm CPF: guarde-os em `docs/inpi/privado/` ou fora do
  repositório. O `.gitignore` impede que sejam enviados ao GitHub.
- Versões futuras com mudanças relevantes podem ser registradas de novo, com novo ZIP e novo
  resumo.
