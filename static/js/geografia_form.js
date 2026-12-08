(function (global) {
    function isoDe(data, paisId) {
        const pais = (data.paises || []).find(function (p) { return String(p.id) === String(paisId); });
        return pais ? pais.iso : '';
    }

    function setAyuda(input, texto) {
        if (!input) return;
        const wrap = input.closest('div');
        const help = wrap ? wrap.querySelector('.form-text') : null;
        if (help) help.textContent = texto;
    }

    function setOpciones(select, filas, valorActual, etiquetaNombre) {
        if (!select) return;
        const actual = valorActual === undefined ? select.value : valorActual;
        select.innerHTML = '<option value="">—</option>';
        (filas || []).forEach(function (fila) {
            const opt = document.createElement('option');
            opt.value = fila.id;
            opt.textContent = fila[etiquetaNombre || 'nombre'];
            if (String(fila.id) === String(actual)) opt.selected = true;
            select.appendChild(opt);
        });
    }

    function aplicarValidacion(cfg, iso) {
        const esEC = iso === 'EC';
        const iden = document.getElementById(cfg.identificacion);
        const tel = document.getElementById(cfg.telefono);
        if (iden) {
            iden.maxLength = esEC ? 13 : 40;
            if (esEC) {
                iden.required = true;
                iden.setAttribute('inputmode', 'numeric');
                iden.setAttribute('pattern', '\\d{13}');
                iden.setAttribute('placeholder', '13 dígitos');
            } else {
                iden.required = false;
                iden.removeAttribute('pattern');
                iden.setAttribute('inputmode', 'text');
                iden.setAttribute('placeholder', 'EIN / Tax ID');
            }
            setAyuda(
                iden,
                esEC
                    ? 'Ecuador: exactamente 13 números.'
                    : 'Identificador fiscal internacional (4 a 40 caracteres).'
            );
        }
        if (tel) {
            tel.maxLength = esEC ? 10 : 30;
            if (esEC) {
                tel.setAttribute('inputmode', 'numeric');
                tel.setAttribute('pattern', '\\d{10}');
                tel.setAttribute('placeholder', '10 dígitos');
            } else {
                tel.removeAttribute('pattern');
                tel.setAttribute('inputmode', 'tel');
                tel.setAttribute('placeholder', 'Incluye código de país');
            }
            setAyuda(
                tel,
                esEC
                    ? 'Ecuador: 10 dígitos, sin letras.'
                    : 'Formato internacional (6 a 30 caracteres).'
            );
        }
        const etiqueta = document.querySelector(cfg.labelDivision);
        if (etiqueta) {
            const nodo = Array.from(etiqueta.childNodes).find(function (n) { return n.nodeType === 3; });
            const texto = iso === 'US' ? 'Estado ' : (iso === 'EC' ? 'Provincia ' : 'Provincia / Estado ');
            if (nodo) nodo.textContent = texto;
            else etiqueta.insertBefore(document.createTextNode(texto), etiqueta.firstChild);
        }
    }

    function init(cfg) {
        const dataEl = document.getElementById(cfg.dataId || 'geografia-data');
        if (!dataEl) return;
        const data = JSON.parse(dataEl.textContent || '{}');
        const pais = document.getElementById(cfg.pais);
        const division = document.getElementById(cfg.division);
        const ciudad = document.getElementById(cfg.ciudad);
        if (!pais) return;

        const ciudadActual = ciudad ? ciudad.value : '';
        const divisionActual = division ? division.value : '';

        function refrescarCiudades(divId, keep) {
            setOpciones(ciudad, data.ciudades[String(divId)] || [], keep);
        }

        function refrescarDivisiones(paisId, keepDiv, keepCity) {
            const filas = data.divisiones[String(paisId)] || [];
            setOpciones(division, filas, keepDiv);
            const divId = division ? division.value : '';
            refrescarCiudades(divId, keepCity);
            aplicarValidacion(cfg, isoDe(data, paisId));
        }

        pais.addEventListener('change', function () {
            refrescarDivisiones(pais.value, '', '');
        });
        if (division) {
            division.addEventListener('change', function () {
                refrescarCiudades(division.value, '');
            });
        }
        refrescarDivisiones(pais.value, divisionActual, ciudadActual);
    }

    global.FrecanvalGeo = { init: init };
})(window);
