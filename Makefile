# Makefile - Linux / macOS (GCC or Clang)
#   make        build the three test programs
#   make run    build and run them; outputs go to output/<program>/
#   make clean  remove executables

CC     = gcc
CFLAGS = -std=c99 -Wall -Wextra -O2 -Isrc
PROGS  = doctor_program example_program grades_program

all: $(PROGS)

%: tests/%.c src/profiler.c src/profiler.h
	$(CC) $(CFLAGS) -o $@ tests/$@.c src/profiler.c

run: all
	mkdir -p output/doctor_program output/example_program output/grades_program
	cd output/doctor_program  && ../../doctor_program  > console_output.txt
	cd output/example_program && ../../example_program > console_output.txt
	cd output/grades_program  && ../../grades_program ../../tests/scores.txt > console_output.txt
	@echo "done - see the output/ folder"

clean:
	rm -f $(PROGS) *.exe

.PHONY: all run clean
