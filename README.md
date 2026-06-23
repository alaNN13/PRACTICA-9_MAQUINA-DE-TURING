# Universal Turing Machine (MTU) - Practice 9

**Course:** Theory of Computation  
**Author:** Alan Gabriel Ramírez Nolasco  

## Description
This repository contains the final project for the Universal Turing Machine (MTU). The machine was designed using JFLAP and it uses a 3-tape architecture to separate the instructions (ROM), the state memory, and the input data. 

The project demonstrates how a single hardware (the MTU) can run different programs without changing its physical states. We tested three different machines using an unary compilation code (Hopcroft-Copstein schema):
1. **M1:** A recognizer for the language 0^n1.
2. **M2:** A palindrome recognizer.
3. **M3:** A bit inverter (acting as a transducer).

## Folder Structure
- `Reporte_Final.pdf`: The main document. It contains the theoretical introduction, architecture design, transition tables, and the visual evidence of the tests. Please read this file first.
- `main.tex`: The LaTeX source code used to generate the report.
- `img/`: Folder containing all the screenshots and traces used in the report.
- `MTU.jff`: The JFLAP file with the Universal Turing Machine ready to be executed.
- `EJERCICIO 1/` and `EJERCICIO 2/`: Folders containing previous models and analysis.

## Execution Notes (Important)
If you want to test the `MTU.jff` file in JFLAP, please use the **"Step"** or **"Trace"** execution options. 

Because the unary code in Tape 1 is very long, using the "Multiple Runs" option in JFLAP can cause buffer errors or infinite loops. The machine works perfectly in a step-by-step simulation, as demonstrated in the PDF report.