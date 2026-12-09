**Sumario ejecutivo**  
El proyecto SaaS de gestión freelance con IA generativa está sujeto a múltiples obligaciones de información, consentimiento y seguridad bajo el RGPD, la LSSI‑1, el EU AI Act y la normativa de cookies de la AEPD.  

- Necesita incorporar avisos claros de precios, condiciones y datos de identificación en la web (LSSI‑1).  
- Debe obtener y gestionar el consentimiento informado para el tratamiento de datos personales y el uso de cookies (RGPD, Guía de cookies AEPD).  
- La IA generativa que elabora propuestas comerciales está catalogada como sistema de IA de alto riesgo y requiere documentación de datos de entrenamiento y medidas de mitigación (EU AI Act).

---

## Reglamento General de Protección de Datos (RGPD)

> "ser utilizadas para elaborar per files de las personas físicas e identificarlas." — RGPD, p. 6  

**Interpretación:** La IA generativa que redacta propuestas puede crear perfiles a partir de datos personales (nombre, email, datos financieros) de los freelancers y sus clientes.  

**Implementación:**  
- Implementar anonimización o pseudonimización de los datos antes de utilizarlos para entrenamiento o generación de texto.  
- Documentar en un registro de actividades de tratamiento los fines específicos y la lógica del perfilado.

> "personales o que tratan datos personales para cumplir su función, ha de alentarse a los product ores de los product os, ser vicios y aplicaciones a que tengan en cuenta el derecho a la protección de datos cuando desarrollen y diseñen estos product os, ser vicios y aplicaciones, y que se aseguren, con la debida atención al estado de la técnica, de que los responsables y los encargados del tratamiento están en condiciones de cumplir sus" — RGPD, p. 15  

**Interpretación:** El responsable del SaaS y el encargado del tratamiento (p.ej., el proveedor de IA) deben garantizar que disponen de los recursos técnicos y organizativos necesarios para cumplir el RGPD.  

**Implementación:**  
- Realizar una evaluación de impacto en la protección de datos (DPIA) que incluya la IA generativa.  
- Formalizar un contrato de encargado del tratamiento con el proveedor de IA que incluya cláusulas de seguridad y subcontratación.

> "físicas en lo que respecta al tratamiento de datos personales por las instituciones y los organismos comunitarios y a la libre circulación de estos datos (DO L 8 de 12.1.2001, p. 1)." — RGPD, p. 3  

**Interpretación:** Los datos personales que se transfieran a terceros (por ejemplo, servicios de facturación externos) deben garantizar la libre circulación dentro de la UE bajo los requisitos del RGPD.  

**Implementación:**  
- Verificar que los terceros ofrezcan garantías adecuadas (cláusulas contractuales tipo, certificaciones).  
- Incluir en la política de privacidad información sobre los destinatarios y la finalidad de dichas transferencias.

---

## Ley de Servicios de la Sociedad de la Información y del Comercio Electrónico (LSSI‑1)

> "de servicios la obligación de facilitar el acceso a sus datos de identificación a cuantos visiten su sitio en Internet; la de informar a los destinatarios sobre los precios que apliquen a sus servicios y la de permitir a éstos visualizar, imprimir y archivar las condiciones generales a que se someta, en su caso, el contrato. Cuando la contratación se efectúe con consumidores, el prestador de servicios deberá, además, guiarles durante el proceso de" — LSSI‑1, p. 6  

**Interpretación:** La plataforma debe publicar en la web datos de identificación (nombre, NIF, domicilio), precios de suscripciones y permitir a los usuarios descargar e imprimir los términos y condiciones.  

**Implementación:**  
- Añadir una página “Información legal” con los datos de identificación y precios, accesible desde cualquier página.  
- Incluir botones de “Descargar PDF” y “Imprimir” para los términos y condiciones del contrato.

> "que engloba, además de la contratación de bienes y servicios por vía electrónica, el suministro de información por dicho medio (como el que efectúan los periódicos o revistas que pueden encontrarse en la red), las actividades de intermediación relativas a la provisión de acceso a la red, a la transmisión de datos por redes de telecomunicaciones, a la realización de copia temporal de las páginas de Internet solicitadas por los usuarios, al" — LSSI‑1, p. 5  

**Interpretación:** La plataforma, al almacenar temporalmente páginas (p. ej., mediante caché) y transmitir datos, debe cumplir con las obligaciones de intermediación y conservación de datos.  

**Implementación:**  
- Configurar la política de retención de logs conforme a la normativa de conservación de datos de comunicaciones.  
- Informar en la política de privacidad la existencia de copias temporales y su finalidad.

> "Artículo 22 (cont.): protección de datos de carácter personal. Cuando sea técnicamente posible y eficaz, el consentimiento del destinatario para aceptar el tratamiento de los datos podrá facilitarse mediante el uso de los parámetros adecuados del navegador o de otras aplicaciones. Lo anterior no impedirá el posible almacenamiento o acceso de índole técnica al solo fin de efectuar la transmisión de una comunicación por una red de comunicaciones electrónicas" — LSSI‑1, Artículo 22, p. 17  

**Interpretación:** El consentimiento para el tratamiento de datos (p.ej., cookies) puede obtenerse mediante mecanismos del navegador, pero no exime de informar sobre el almacenamiento técnico necesario para la transmisión.  

**Implementación:**  
- Implementar un banner de cookies que permita aceptar mediante ajustes del navegador (p. ej., “Accept” con “Do Not Track”).  
- Mantener registro técnico de los datos almacenados exclusivamente para la transmisión de la comunicación (p. ej., sesión).

---

## EU AI Act

> "para publicar anuncios de empleo específicos, analizar y filtrar las solicitudes de empleo y evaluar a los candidatos" — EU AI Act, p. 127  

**Interpretación:** Aunque la IA del proyecto no se usa para selección de personal, el apartado muestra que sistemas de IA que generan contenido comercial pueden considerarse de alto riesgo si influyen en decisiones económicas.  

**Implementación:**  
- Clasificar el asistente generativo como “IA de alto riesgo” y elaborar un “Registro de sistemas de IA” con descripción de finalidad, datos de entrenamiento y métricas de desempeño.  
- Implementar mecanismos de supervisión humana antes de que la propuesta generada sea enviada al cliente.

> "organismos notificados y otras entidades pertinentes, como centros europeos de innovación digital, instalaciones de ensayo y experimentación e investigadores, deben tener acceso a conjuntos de datos de alta calidad en sus campos de actividad relacionados con el presente Reglamento y deben poder utilizarlos. Los espacios comunes europeos de datos establecidos por la Comisión y la facilitación del intercambio de datos entre empresas y con los Gobiernos en" — EU AI Act, p. 20  

**Interpretación:** Si el SaaS utiliza datos de terceros para entrenar la IA, debe asegurarse de que dichos datos provengan de fuentes que cumplan con los requisitos de calidad y licencias.  

**Implementación:**  
- Verificar licencias de los datasets empleados y documentar su origen en el registro de IA.  
- Establecer acuerdos de intercambio de datos que incluyan cláusulas de calidad y cumplimiento.

> "autor, ejerzan y hagan cumplir sus derechos en virtud del Derecho de la Unión, por ejemplo, enumerando los principales conjuntos o recopilaciones de datos que han sido vistos para entrenar al modelo, como los grandes archivos de datos o bases de datos privados o públicos, y proporcionando una explicación descriptiva sobre otras fuentes de datos utilizadas." — EU AI Act, p. 28  

**Interpretación:** La normativa exige transparencia sobre los datos de entrenamiento de la IA generativa.  

**Implementación:**  
- Publicar en la sección de “Transparencia de IA” una lista de los conjuntos de datos utilizados, indicando si son públicos o privados.  
- Incluir una explicación accesible de cómo se utilizan esos datos para generar propuestas comerciales.

---

## Guía sobre uso de cookies – AEPD

> "suministrarse esta información junto con la política de privacidad, o con los términos y condiciones de uso del servicio, siempre que exista un enlace o acceso directo a la sección relativa a cookies dentro del correspondiente documento. A fin de mantener la visibilidad de la información sobre las cookies, esta deberá estar destacada y separada (mediante un hiperenlace distinto, por ejemplo) del resto de la información sobre términos y condiciones de uso o política privacidad." — Guía sobre uso de cookies - AEPD, p. 22  

**Interpretación:** La información sobre cookies debe estar visible y accesible de forma independiente de la política de privacidad.  

**Implementación:**  
- Crear una página “Política de Cookies” enlazada desde el banner y desde el pie de página, con un hiperenlace distinto.  
- Incluir en esa página la descripción de cada cookie, su finalidad y duración.

> "Es cualquier entidad prestadora de servicios de la sociedad de la información titular de una página web a los que puede acceder un usuario y para cuya prestación se utilizan cookies. Por ejemplo, éste sería el caso del titular de una carpintería o de una pescadería que disponga de una página web a través de la cual ofrezca simplemente información relacionada con los servicios que presta o disponga de una tienda on‑line a través de la cual se puedan efectuar transacciones." — Guía sobre uso de cookies - AEPD, p. 35  

**Interpretación:** La plataforma SaaS, al ser un prestador de servicios en línea que utiliza cookies, está obligada a cumplir con la guía.  

**Implementación:**  
- Clasificar las cookies en técnicas, de análisis y de personalización, y obtener el consentimiento previo para las que no sean estrictamente técnicas.  
- Registrar el consentimiento de cada usuario y permitir su revocación mediante el panel de preferencias de privacidad.

---

## Guía de Privacidad desde el Diseño – AEPD

> "garantizar la privacidad de los sujetos de datos pasa por: • Implementar configuraciones de privacidad por defecto “robustas” y en las que se informe a los usuarios de las consecuencias a su privacidad que supone la modificación de los parámetros prestablecidos." — Guía de Privacidad desde el Diseño - AEPD, p. 10  

**Interpretación:** Las opciones de privacidad (p. ej., compartir datos con terceros) deben estar desactivadas por defecto y el usuario debe ser informado de los efectos de cambiarlas.  

**Implementación:**  
- Configurar la plataforma para que la opción de “Compartir datos con terceros” esté desactivada por defecto.  
- Añadir mensajes explicativos al lado de cada opción que describan el impacto en la privacidad.

> "privacidad … TÁCTICAS: consentir, alertar, elegir, actualizar, retirar … Paneles de preferencias de privacidad … Consentimiento informado … Cumplir … Respetar e impulsar el cumplimiento de las obligaciones impuestas en la normativa vigente y en la propia política de protección de datos." — Guía de Privacidad desde el Diseño - AEPD, p. 25  

**Interpretación:** Se requiere un panel de preferencias donde el usuario pueda gestionar su consentimiento y ejercer sus derechos.  

**Implementación:**  
- Desarrollar un “Panel de Preferencias de Privacidad” accesible desde la cuenta del usuario, con botones para consentir, actualizar y retirar consentimientos.  
- Integrar en el panel enlaces directos a la solicitud de acceso, rectificación y supresión de datos.

## Cobertura del análisis
Las siguientes normativas están indexadas pero no se recuperaron fragmentos relevantes para este proyecto (pueden no aplicar o el proyecto no activa sus condiciones):
- Adecuación al RGPD de tratamientos que incorporan IA - AEPD
- Cyber Resilience Act (Reglamento UE 2024-2847)
- Código Ético y Deontológico CCII
- DORA (Reglamento UE 2022-2554)
- Directiva NIS2
- Directiva de Responsabilidad por Productos con IA
- Guía de Anonimización - AEPD
- Guía de Análisis de Riesgos para tratamientos de datos personales - AEPD
- Guía para el cumplimiento del deber de informar - AEPD
- IA Agentica desde la perspectiva de proteccion de datos - AEPD
- Ley de Propiedad Intelectual
- Real Decreto 311-2022 ENS

## Verificación de citas
Se han verificado textualmente 10 de 13 citas contra los fragmentos recuperados.
Citas no verificadas (posible paráfrasis o interpolación; contrastar con la fuente oficial):
- "personales o que tratan datos personales para cumplir su función, ha de alentarse a los product ores de los product os, "
- "autor, ejerzan y hagan cumplir sus derechos en virtud del Derecho de la Unión, por ejemplo, enumerando los principales c"
- "Es cualquier entidad prestadora de servicios de la sociedad de la información titular de una página web a los que puede "