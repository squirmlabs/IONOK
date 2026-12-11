/* SPDX-License-Identifier: GPL-3.0-only */
/* Prints the names behind the text sweep's files (host/m2k_host.c --text-sweep, mMM_pP_S.pbm), one line each:
 *   M <m> <machine name>
 *   P <m> <page> <sub> <page label>
 * Built and run by tools/render_screens.sh; walks machines and pages in the same order as text_sweep. */
#include <stdio.h>
#include "../../firmware/src/m2k_core.c"

int main(void)
{
    m2k_init(2000);
    for (int m = 0; m < M_COUNT; m++) {
        printf("M %d %s\n", m, MI[m].name);
        ui.trk = 0;
        set_machine(m);
        for (int pg = 0; pg < PG_COUNT; pg++)
            for (int sub = 0; sub < nsub(pg); sub++) {
                char o[16] = {0};
                ui.page = (uint8_t)pg; ui.sub = (uint8_t)sub;
                page_label(pg, sub, o);
                printf("P %d %d %d %s\n", m, pg, sub, o);
            }
    }
    return 0;
}
