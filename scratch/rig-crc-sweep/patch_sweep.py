import sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
fn = r'''
/* TEMPORARY TEST: output CRC failures per SPI clock and pin drive strength. The CRC is valid on every frame. */
static void crc_sweep(void)
{
    static const int hz[] = {2000000, 1000000, 500000, 250000};
    static const gpio_drive_cap_t cap[] = {GPIO_DRIVE_CAP_2, GPIO_DRIVE_CAP_0};
    for (int d = 0; d < 2; d++) {
        for (int i = 0; i < 4; i++) {
            adc_spi_cfg_t c = {1, hz[i], false, 2, 2, 0};
            ESP_ERROR_CHECK(adc_attach(&c));
            gpio_set_drive_capability(PIN_SCK, cap[d]);
            gpio_set_drive_capability(PIN_MOSI, cap[d]);
            gpio_set_drive_capability(PIN_CS_ADC, cap[d]);
            int bad = 0, err = 0, id_ok = 0;
            adc_frame_t f;
            for (int n = 0; n < 1000; n++) {
                if (adc_frame(ADC_CMD_NULL, 0, &f) != ESP_OK) {
                    err++;
                } else if (f.crc_rx != f.crc_calc) {
                    bad++;
                }
                if (n % 50 == 49) {
                    vTaskDelay(1);
                }
            }
            for (int n = 0; n < 100; n++) {
                uint16_t id = 0;
                (void)adc_rreg(ADC_REG_ID, &id);
                id_ok += (id & 0xFF00) == 0x2200;
            }
            vTaskDelay(1);
            link_txt("[SWEEP] sclk=%d drive=%s: crc_bad=%d/1000 spi_err=%d id_ok=%d/100\n", hz[i],
                     d ? "weak" : "default", bad, err, id_ok);
        }
    }
    ESP_ERROR_CHECK(adc_attach(&s_adc_spi_fixed));
    gpio_set_drive_capability(PIN_SCK, GPIO_DRIVE_CAP_2);
    gpio_set_drive_capability(PIN_MOSI, GPIO_DRIVE_CAP_2);
    gpio_set_drive_capability(PIN_CS_ADC, GPIO_DRIVE_CAP_2);
}

/* ---------------------------------------------------------------- main */
void app_main(void)
'''
a = "\n/* ---------------------------------------------------------------- main */\nvoid app_main(void)\n"
assert s.count(a) == 1; s = s.replace(a, fn)
b = "    /* Start the reader on core 1 (the DRDY ISR is installed from there). */\n"
assert s.count(b) == 1; s = s.replace(b, "    crc_sweep();\n\n" + b)
open(p, "w", encoding="utf-8").write(s)
