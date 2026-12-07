/** @odoo-module **/
import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class InvestigacionDashboard extends Component {
    static template = "gestion_investigacion.Dashboard";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({ loading: true, data: null, error: null });
        onWillStart(async () => {
            await this.load();
        });
    }

    async load() {
        this.state.loading = true;
        this.state.error = null;
        try {
            this.state.data = await this.orm.call(
                "investigacion.proyecto",
                "get_dashboard_data",
                []
            );
        } catch (e) {
            this.state.error = (e && e.message) || String(e);
        }
        this.state.loading = false;
    }

    /** Ancho de barra (0-100) acotado para evitar desbordes visuales. */
    barWidth(value) {
        const v = Number(value) || 0;
        return Math.max(0, Math.min(100, v));
    }

    /** Máximo de un campo en una lista, para escalar barras de conteo. */
    maxOf(list, field) {
        return Math.max(1, ...list.map((r) => Number(r[field]) || 0));
    }

    countWidth(list, row, field) {
        return Math.round(((Number(row[field]) || 0) / this.maxOf(list, field)) * 100);
    }

    formatMoney(value) {
        return "S/ " + Number(value || 0).toLocaleString("es-PE", { maximumFractionDigits: 0 });
    }

    openProyectos() {
        this.action.doAction("gestion_investigacion.action_investigacion_proyecto");
    }
}

registry.category("actions").add("gestion_investigacion.dashboard", InvestigacionDashboard);
