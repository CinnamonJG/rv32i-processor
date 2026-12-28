SIM = icarus
TOPLEVEL_LANG = verilog

UNIT ?= alu

VERILOG_SOURCES = $(abspath ../src/$(UNIT).v)

COCOTB_TOPLEVEL = rv32i_$(UNIT)
COCOTB_TEST_MODULES = test_$(UNIT)

SIM_BUILD = sim_build/$(UNIT)

WAVES = 1

include $(shell cocotb-config --makefiles)/Makefile.sim