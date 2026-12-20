SHELL := /bin/bash

.PHONY: demo demo-fast lab1 lab1-fast lab2 lab2-fast plots plots-lab1 plots-lab2 clean help

demo: lab1 lab2
	@printf '\n==============================================================================\n'
	@printf '  Готово: Lab1 и Lab2 собраны, дизассемблеры и полные замеры обновлены.\n'
	@printf '  Графики: make plots (все) | make plots-lab1 | make plots-lab2\n'
	@printf '==============================================================================\n'

demo-fast: lab1-fast lab2-fast
	@printf '\n==============================================================================\n'
	@printf '  Готово: быстрый показ Lab1 + Lab2 завершён (run_output.txt не перезаписаны).\n'
	@printf '  Графики: make plots (все) | make plots-lab1 | make plots-lab2\n'
	@printf '==============================================================================\n'

lab1:
	@printf '\n==============================================================================\n'
	@printf '  ЛАБОРАТОРНАЯ РАБОТА № 1 — Ассоциативность кэш-памяти (полный показ)\n'
	@printf '==============================================================================\n'
	@$(MAKE) --no-print-directory -C Lab1 show

lab1-fast:
	@printf '\n==============================================================================\n'
	@printf '  ЛАБОРАТОРНАЯ РАБОТА № 1 — Ассоциативность кэш-памяти (быстрый показ)\n'
	@printf '==============================================================================\n'
	@$(MAKE) --no-print-directory -C Lab1 show-fast

lab2:
	@printf '\n==============================================================================\n'
	@printf '  ЛАБОРАТОРНАЯ РАБОТА № 2 — Векторизация перемножения матриц (полный показ)\n'
	@printf '==============================================================================\n'
	@$(MAKE) --no-print-directory -C Lab2 show

lab2-fast:
	@printf '\n==============================================================================\n'
	@printf '  ЛАБОРАТОРНАЯ РАБОТА № 2 — Векторизация перемножения матриц (быстрый показ)\n'
	@printf '==============================================================================\n'
	@$(MAKE) --no-print-directory -C Lab2 show-fast

plots:
	open Lab1/results/fig*.png Lab2/results/fig*.png

plots-lab1:
	open Lab1/results/fig*.png

plots-lab2:
	open Lab2/results/fig*.png

clean:
	@$(MAKE) --no-print-directory -C Lab1 clean
	@$(MAKE) --no-print-directory -C Lab2 clean

help:
	@printf 'Доступные команды (из корня АПИТКУДА):\n'
	@printf '  make / make demo       Полный показ Lab1 + Lab2 (~1.5-2 мин, обновляет results/)\n'
	@printf '  make demo-fast         Быстрый показ Lab1 (l1p) + Lab2 (1536 + 333x277x419) (~40 с)\n'
	@printf '  make lab1              Полный показ только Lab1\n'
	@printf '  make lab1-fast         Быстрый показ только Lab1 (l1p + disasm)\n'
	@printf '  make lab2              Полный показ только Lab2\n'
	@printf '  make lab2-fast         Быстрый показ только Lab2 (1536 + rect + rpass + disasm)\n'
	@printf '  make plots             Открыть все графики Lab1 + Lab2 в Preview\n'
	@printf '  make plots-lab1        Открыть только графики Lab1 в Preview\n'
	@printf '  make plots-lab2        Открыть только графики Lab2 в Preview\n'
	@printf '  make clean             Очистить build/ в обеих лабах\n'
