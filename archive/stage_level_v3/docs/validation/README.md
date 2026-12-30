# Validation outputs

Produced by `src/validate_metrics.py` (fixed seeds) from `data/processed/stage_results.csv`, except `label_sensitivity.csv` (`tools/label_sensitivity.py`). File and column names come from the original run; some are Portuguese and are kept so that the files stay comparable with earlier checkpoints. Glossary:

| File | Content | Portuguese names |
|---|---|---|
| `sim_parametros.csv` | Parameter recovery on simulated data with the same design | `parametro` = parameter, `verdadeiro` = true value, `vies_log_medio` = mean bias on the log scale, `dp_log` = sd of the log error, `cobertura_IC95` = coverage of the 95 % intervals |
| `sim_resumo.json` | Summary of the simulation (24 replicates) | `convergiu` = share converged, `corr_a_media` = mean correlation between estimated and true ability, `rmse_a_media`, `sd_a_verdadeiro_medio` = mean true sd of ability, `z_a_*`/`z_b_*` = standardised errors (`media` = mean, `dp` = sd), `cobertura90_b` = 90 % coverage of specialisation, `fiabilidade_prevista` = predicted reliability of a, c, b, `pbest_acerto_terreno_top` = hit rate of the terrain with the highest p_best, `calibracao_pbest` = calibration (`intervalo` = interval, `taxa_acerto` = hit rate) |
| `loeo_celulas.csv`, `forward_celulas.csv` | One row per held-out rider×terrain cell with every method's prediction | `celulas` = cells (columns are English) |
| `loeo_resumo.csv`, `forward_resumo.csv` | Weighted MSE, skill against the terrain-only baseline, Spearman and Pearson per method | `conjunto` = set of cells, `metodo` = method, `n_celulas` = number of cells, `skill_vs_terreno` = skill against the terrain baseline. Methods: "terreno (sem informação do ciclista)" = terrain-only baseline; "média bruta ciclista×terreno" = raw rider×terrain mean; "v2 (encolhimento por momentos)" = v2 method-of-moments shrinkage; "REML só capacidade geral a" = REML with general ability only; "REML a + b (modelo v3)" = REML with ability and specialisation. Sets: "células comuns (ciclista viu o terreno no treino)" = common cells (the rider saw the terrain in training); "ciclista no treino mas terreno novo" = rider in training but a new terrain |
| `loeo_bootstrap.json`, `forward_bootstrap.json` | Bootstrap by rider of the wMSE difference (other method minus REML a+b; positive = REML better) | `diferenca_wMSE` = wMSE difference, `media` = mean, `ic95` = 95 % interval |
| `residuos.csv` | Normality of the within-cell residuals of the Blom scores | `terreno` = terrain (`todos` = all), `dp` = sd, `assimetria` = skewness, `curtose_excesso` = excess kurtosis, `max_desvio_quantis_vs_normal` = largest quantile deviation from the normal |
| `label_sensitivity.csv` | How many riders change dominant profile if terrain labels come from another source (English) | |

Reading the main result (D-03): leave-one-edition-out weighted MSE 0.2890 for the v2 method against 0.2849 for REML; forward-chaining 0.3127 against 0.3089.
