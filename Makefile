SHELL := /bin/sh

PROJECT      := raylib_ns
VERSION      := $(shell cat VERSION)
CC           ?= cc
AR           ?= ar
PYTHON       ?= python3
PKG_CONFIG   ?= pkg-config

PREFIX       ?= /usr/local
LIBDIR       ?= $(PREFIX)/lib
INCLUDEDIR   ?= $(PREFIX)/include
PKGCONFIGDIR ?= $(LIBDIR)/pkgconfig

RAYLIB_HEADER ?= /usr/include/raylib.h
RAYLIB_HEADER_DIR := $(dir $(RAYLIB_HEADER))
RAYLIB_CFLAGS := $(shell $(PKG_CONFIG) --cflags raylib 2>/dev/null)
RAYLIB_LIBS   := $(shell $(PKG_CONFIG) --libs raylib 2>/dev/null)

CPPFLAGS      += -I$(BUILD_DIR)/generated -I$(RAYLIB_HEADER_DIR)
CFLAGS        += -std=c99 -O2 -Wall -Wextra
PICFLAGS      := -fPIC
LDFLAGS       ?=

BUILD_DIR     := build
GENERATED_DIR := $(BUILD_DIR)/generated
OBJ_DIR       := $(BUILD_DIR)/obj
LIB_DIR       := $(BUILD_DIR)/lib
BIN_DIR       := $(BUILD_DIR)/bin

GENERATOR     := tools/generate_raylib_ns.py
GENERATED_H   := $(GENERATED_DIR)/raylib_ns.h
GENERATED_C   := $(GENERATED_DIR)/raylib_ns.c
OBJECT        := $(OBJ_DIR)/raylib_ns.o
STATIC_LIB    := $(LIB_DIR)/libraylib_ns.a
SHARED_REAL   := $(LIB_DIR)/libraylib_ns.so.$(VERSION)
SHARED_SONAME := $(LIB_DIR)/libraylib_ns.so.0
SHARED_LIB    := $(LIB_DIR)/libraylib_ns.so
EXAMPLE       := $(BIN_DIR)/raylib_ns_example
PKGCONFIG     := $(BUILD_DIR)/raylib_ns.pc

INSTALL_HEADER := $(INCLUDEDIR)/raylib_ns.h
INSTALL_STATIC := $(LIBDIR)/libraylib_ns.a
INSTALL_SHARED := $(LIBDIR)/libraylib_ns.so
INSTALL_PC     := $(PKGCONFIGDIR)/raylib_ns.pc

DIST_DIR      := dist
DIST_FILE     := $(DIST_DIR)/$(PROJECT)-$(VERSION).zip

.PHONY: all generate object static shared example clean install uninstall check dist help

all: static shared example

help:
	@printf '%s\n' \
		'build targets:' \
		'  make              build static + shared + example' \
		'  make generate     generate raylib_ns.h/.c' \
		'  make object       build raylib_ns.o' \
		'  make static       build libraylib_ns.a' \
		'  make shared       build libraylib_ns.so' \
		'  make example      build the C example' \
		'  make check        verify that raylib is visible to pkg-config' \
		'  make install      install headers/libs/pkg-config metadata' \
		'  make uninstall    remove installed files' \
		'  make clean        remove build artifacts' \
		'  make dist         create release ZIP'

check:
	@command -v $(PYTHON) >/dev/null || { echo 'error: python3 is required'; exit 1; }
	@command -v $(PKG_CONFIG) >/dev/null || { echo 'error: pkg-config is required'; exit 1; }
	@$(PKG_CONFIG) --exists raylib || { echo 'error: raylib was not found by pkg-config'; exit 1; }
	@test -f "$(RAYLIB_HEADER)" || { echo 'error: raylib header not found: $(RAYLIB_HEADER)'; exit 1; }
	@echo "raylib: $$($(PKG_CONFIG) --modversion raylib)"
	@echo "header: $(RAYLIB_HEADER)"

$(GENERATED_H) $(GENERATED_C): $(RAYLIB_HEADER) $(GENERATOR)
	@mkdir -p $(GENERATED_DIR)
	$(PYTHON) $(GENERATOR) $(RAYLIB_HEADER) $(GENERATED_DIR)

# Generate only.
generate: $(GENERATED_H) $(GENERATED_C)

$(OBJECT): $(GENERATED_C) $(GENERATED_H)
	@mkdir -p $(OBJ_DIR)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(PICFLAGS) $(RAYLIB_CFLAGS) -c $(GENERATED_C) -o $(OBJECT)

object: $(OBJECT)

$(STATIC_LIB): $(OBJECT)
	@mkdir -p $(LIB_DIR)
	$(AR) rcs $(STATIC_LIB) $(OBJECT)

static: $(STATIC_LIB)

$(SHARED_REAL): $(OBJECT)
	@mkdir -p $(LIB_DIR)
	$(CC) -shared -Wl,-soname,libraylib_ns.so.0 $(LDFLAGS) -o $(SHARED_REAL) $(OBJECT) $(RAYLIB_LIBS)
	ln -sfn $(notdir $(SHARED_REAL)) $(SHARED_SONAME)
	ln -sfn $(notdir $(SHARED_SONAME)) $(SHARED_LIB)

$(SHARED_LIB): $(SHARED_REAL)

shared: $(SHARED_LIB)

$(EXAMPLE): examples/basic.c $(GENERATED_H) static
	@mkdir -p $(BIN_DIR)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(RAYLIB_CFLAGS) examples/basic.c \
		-L$(LIB_DIR) -lraylib_ns $(RAYLIB_LIBS) \
		-Wl,-rpath,'$$ORIGIN/../lib' \
		-o $(EXAMPLE)

example: $(EXAMPLE)

$(PKGCONFIG): VERSION
	@mkdir -p $(BUILD_DIR)
	@printf '%s\n' \
		'prefix=$(PREFIX)' \
		'exec_prefix=$${prefix}' \
		'libdir=$${exec_prefix}/lib' \
		'includedir=$${prefix}/include' \
		'' \
		'Name: raylib_ns' \
		'Description: rl_-prefixed compatibility layer for raylib' \
		'Version: $(VERSION)' \
		'Requires: raylib' \
		'Libs: -L$${libdir} -lraylib_ns' \
		'Cflags: -I$${includedir}' \
		> $(PKGCONFIG)

dist: clean
	@mkdir -p $(DIST_DIR)
	@rm -f $(DIST_FILE)
	@command -v zip >/dev/null || { echo 'error: zip is required for make dist'; exit 1; }
	@cd .. && zip -qr "$(abspath $(DIST_FILE))" "$(notdir $(CURDIR))" -x "$(notdir $(CURDIR))/build/*" "$(notdir $(CURDIR))/dist/*"
	@echo "created $(DIST_FILE)"

install: all $(PKGCONFIG)
	@mkdir -p $(INCLUDEDIR) $(LIBDIR) $(PKGCONFIGDIR)
	install -m 0644 $(GENERATED_H) $(INSTALL_HEADER)
	install -m 0644 $(STATIC_LIB) $(INSTALL_STATIC)
	install -m 0755 $(SHARED_REAL) $(LIBDIR)/libraylib_ns.so.$(VERSION)
	ln -sfn libraylib_ns.so.$(VERSION) $(LIBDIR)/libraylib_ns.so.0
	ln -sfn libraylib_ns.so.0 $(INSTALL_SHARED)
	install -m 0644 $(PKGCONFIG) $(INSTALL_PC)
	@echo "installed $(PROJECT) $(VERSION) to $(PREFIX)"

uninstall:
	rm -f $(INSTALL_HEADER) $(INSTALL_STATIC) $(INSTALL_SHARED) $(INSTALL_PC) \
		$(LIBDIR)/libraylib_ns.so.$(VERSION) $(LIBDIR)/libraylib_ns.so.0

clean:
	rm -rf $(BUILD_DIR)
