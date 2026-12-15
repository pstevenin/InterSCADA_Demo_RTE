# RTE Demonstrator

This demonstrator is part of the InterSCADA European project. It aims to assess the generators' stability
for a given list of faults. Here is the overall process of the demonstrator:
- Filter non-critical faults using EEAC algorithm (See https://github.com/rte-france/extended-equal-area-criterion)
- Run Dynawo simulator for remaining list of faults (See https://dynawo.github.io/)

## Requirements
- Python 3.10+

## Install
Install each of the following tools in the same folder.
### Install Dynawo
- Follow ReadMe file in https://github.com/dynawo/dynawo to install packages to have no dependency problems.
Example for Linux-Ubuntu 22.04:
```bash
$> apt install -y \ 
git gcc g++ gfortran autoconf pkgconf automake make libtool cmake hwloc openjdk-8-jdk \ 
libblas-dev liblpsolve55-dev libarchive-dev doxygen doxygen-latex liblapack-dev libexpat1-dev \ 
libsqlite3-dev zlib1g-dev gettext patch clang python3-pip libncurses5-dev libreadline-dev \ 
libdigest-perl-md5-perl unzip gcovr lcov libboost-all-dev  lsb-release libxml2-utils \ 
python3-lxml python3-psutil wget libcurl4-openssl-dev rsync libopenblas-openmp-dev qtbase5-dev \ 
qtchooser qt5-qmake qtbase5-dev-tools
```
- Install fix_dynaswing branch from dynawo.
```bash
git clone https://github.com/dynawo/dynawo
cd dynawo
git checkout fix_dynaswing
python -m venv venv
source venv/bin/activate
echo '#!/bin/bash
export DYNAWO_HOME=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

export DYNAWO_SRC_OPENMODELICA=$DYNAWO_HOME/OpenModelica/Source
export DYNAWO_INSTALL_OPENMODELICA=$DYNAWO_HOME/OpenModelica/Install

export DYNAWO_LOCALE=en_GB
export DYNAWO_RESULTS_SHOW=true
export DYNAWO_BROWSER=firefox

export DYNAWO_NB_PROCESSORS_USED=1
export DYNAWO_BUILD_TYPE=Release
export ADDITIONAL_INCLUDE_FOLDER="/usr/include/c++/11/;/usr/include/x86_64-linux-gnu/c++/11/"
$DYNAWO_HOME/util/envDynawo.sh $@' > myEnvDynawo.sh
chmod +x myEnvDynawo.sh
```
- Modify line 744 in computeJacobian.py in dynawo/sources/ModelicaCompiler:
```bash
sp_res_expr = sp.sympify(rhs_res_expr, locals={'x': x, 'xd': xd, 'pow':sp.Pow , **sym_exprs})
```
- Final build:
```bash
pip install libclang==14.0.6
pip install clang-format==14.0.6
pip install sympy
./myEnvDynawo.sh build-all
```

### Install EEAC
```bash
git clone https://github.com/eRoots-Analytics/RTE-equal-area-criterion-testing EEAC
cd EEAC
python -m venv venv
source venv/bin/activate
pip install -e .
pip install build
python -m build
```

### Install Demo
```bash
git clone https://github.com/pstevenin/InterSCADA_Demo_RTE demo
cd demo
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install -e .[test]
```

## Quick start
Run with param_example.json configuration file:
```bash
demo
```

Run with personal configuration file:
```bash
demo -c /path/to/config.json
```

## Run tests

After installing the demo in a virtual environment:
```bash
source venv/bin/activate
pip install -e .[test]
pytest
```

## Simulation Inputs

### Dynawo Inputs (all in same folder)
- Dynamic file (XML): *.dyd
- Network file (XML): *.iidm
- Configuration file (XML): *.jobs
- Parameters file (XML): *.par

### EEAC Input
- EEAC configuration file: eeac_param.json

### Faults Inputs (all in same folder)
- One file per fault: *.json
