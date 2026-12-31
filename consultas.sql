-- 1. Quantas páginas com texto cada documento tem, com o nome da Câmara ao lado?
SELECT
    c.nome AS camara,
    d.tipo AS documento,
    d.arquivo,
    COUNT(p.id) AS paginas_com_texto
FROM documentos d
JOIN camaras c ON c.id = d.camara_id
LEFT JOIN paginas p
    ON p.documento_id = d.id
   AND TRIM(p.texto) <> ''
GROUP BY d.id, c.nome, d.tipo, d.arquivo
ORDER BY c.nome, d.tipo;

-- 2. Quais Câmaras da lista não têm nenhum documento no banco?
SELECT c.nome AS camara
FROM camaras c
LEFT JOIN documentos d ON d.camara_id = c.id
WHERE d.id IS NULL
ORDER BY c.nome;

-- 3. Existe algum documento repetido?
SELECT
    c.nome AS camara,
    d.tipo AS documento,
    COUNT(*) AS quantidade
FROM documentos d
JOIN camaras c ON c.id = d.camara_id
GROUP BY d.camara_id, d.tipo
HAVING COUNT(*) > 1;

-- 4. Quais páginas têm menos de 200 letras, e de que origem elas são?
SELECT
    c.nome AS camara,
    d.tipo AS documento,
    p.numero_pagina,
    p.origem,
    LENGTH(p.texto) AS tamanho_texto
FROM paginas p
JOIN documentos d ON d.id = p.documento_id
JOIN camaras c ON c.id = d.camara_id
WHERE LENGTH(p.texto) < 200
ORDER BY c.nome, d.tipo, p.numero_pagina;

-- 5. Em quantas páginas aparece "sessão", e em quantas aparecem "SESSÃO" e "sessao"?
SELECT
    SUM(CASE WHEN INSTR(texto, 'sessão') > 0 THEN 1 ELSE 0 END) AS paginas_com_sessao_minuscula,
    SUM(CASE WHEN INSTR(texto, 'SESSÃO') > 0 THEN 1 ELSE 0 END) AS paginas_com_SESSAO_maiuscula,
    SUM(CASE WHEN INSTR(texto, 'sessao') > 0 THEN 1 ELSE 0 END) AS paginas_com_sessao_sem_acento
FROM paginas;
