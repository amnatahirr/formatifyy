# Paragraph relevance results (TEST split, unseen reports)

flag_precision / flag_recall = about paragraphs flagged as NOT belonging. caught_hard/easy = % of misplaced paragraphs caught when only 5% of good paragraphs may be wrongly flagged (synthetic misplacement test). Threshold and review band chosen on val only.

| method | chapter given | auc | macro_f1 | acc | flag_precision | flag_recall | recall_at_1 | mrr | n_paras | threshold_at_5pct_false_flags | caught_hard | caught_easy | pct_review | local_acc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| MiniLM cosine (zero-shot) | yes | 0.7975 | 0.7353 | 0.7673 | 0.7736 | 0.8891 | 0.2853 | 0.4049 | 354 | 0.509 | 0.1722 | 0.2309 | 82.0 | 0.932 |
| MiniLM cosine (zero-shot) | no | 0.8247 | 0.7664 | 0.7984 | 0.7863 | 0.9315 | 0.3164 | 0.4394 | 354 | 0.513 | 0.219 | 0.3291 | 78.9 | 0.9553 |
| Cross-encoder pretrained (zero-shot) | yes | 0.7878 | 0.7252 | 0.782 | 0.747 | 0.9863 | 0.3192 | 0.4352 | 354 | 0.0 | 0.0654 | 0.1097 | 86.3 | 0.979 |
| Cross-encoder pretrained (zero-shot) | no | 0.8032 | 0.7498 | 0.7975 | 0.7621 | 0.9843 | 0.3531 | 0.475 | 354 | 0.0 | 0.0467 | 0.1224 | 83.8 | 0.9874 |
| Cross-encoder FINE-TUNED (ours) | yes | 0.9237 | 0.8479 | 0.8577 | 0.887 | 0.8858 | 0.4322 | 0.5765 | 354 | 0.04 | 0.4433 | 0.5982 | 15.6 | 0.9065 |
| Cross-encoder FINE-TUNED (ours) | no | 0.9193 | 0.8494 | 0.8589 | 0.8893 | 0.8852 | 0.4294 | 0.5798 | 354 | 0.044 | 0.4246 | 0.5485 | 16.4 | 0.9066 |


## Hand-labelled gold set

| method | chapter given | n | auc | macro_f1 | acc | flag_precision | flag_recall | auto_vs_hand_agreement |
|---|---|---|---|---|---|---|---|---|
| MiniLM cosine (zero-shot) | yes | 109 | 0.7896 | 0.6675 | 0.6697 | 0.5616 | 0.9111 | 0.844 |
| MiniLM cosine (zero-shot) | no | 109 | 0.8438 | 0.7141 | 0.7156 | 0.5972 | 0.9556 | 0.844 |
| Cross-encoder pretrained (zero-shot) | yes | 109 | 0.8535 | 0.6297 | 0.6422 | 0.5357 | 1.0 | 0.844 |
| Cross-encoder pretrained (zero-shot) | no | 109 | 0.8104 | 0.6297 | 0.6422 | 0.5357 | 1.0 | 0.844 |
| Cross-encoder FINE-TUNED (ours) | yes | 109 | 0.9045 | 0.8228 | 0.8257 | 0.76 | 0.8444 | 0.844 |
| Cross-encoder FINE-TUNED (ours) | no | 109 | 0.8819 | 0.8522 | 0.8532 | 0.7636 | 0.9333 | 0.844 |


No API (Claude) baseline was measured: baselines are zero-shot local models.