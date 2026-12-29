// Copyright (c) 2025 Johannes Delport
// This code is licensed under MIT license (see LICENSE for details)
#ifndef JOSIM_SIMULATION_HPP
#define JOSIM_SIMULATION_HPP

#include "JoSIM/Errors.hpp"
#include "JoSIM/LUSolve.hpp"
#include "JoSIM/Matrix.hpp"
#include "JoSIM/Misc.hpp"

#include <cassert>
#include <array>
#include <unordered_map>
#include <suitesparse/klu.h>

namespace JoSIM {

#define TRANSIENT      0
#define DC             1
#define AC             2
#define PHASE          3
#define NONE_SPECIFIED 4

class Results {
  public:
    std::vector<std::optional<std::vector<double>>> xVector;
    std::vector<double>                             timeAxis;
    // Requested applied current-source samples, indexed by sourcegen index.
    std::vector<std::optional<std::vector<double>>> sourceCurrents;
    // Nodal phase at -h and -2h for BDF2 output conversion in either mode.
    std::unordered_map<int64_t, std::array<double, 2>> phaseBefore;
};

class Simulation {
  private:
    // Preserve the existing class layout while retiring the unused selection.
    [[maybe_unused]] bool SLU = false;
    std::vector<double> x_, b_;
    int64_t             simSize_;
    JoSIM::AnalysisType atyp_;
    bool                minOut_;
    bool                needsLU_;
    bool                needsTR_ = true;
    bool                startup_;
    bool                capacitorIC_ = false;
    std::vector<int64_t> nonlinearInductors_;
    int                 nonlinearRetries_ = 0;
    std::string         nonlinearFailure_;
    double              stepSize_, prstep_, prstart_;
    int64_t         simOK_;
    klu_l_symbolic* Symbolic_ = nullptr;
    klu_l_common    Common_{};
    klu_l_numeric*  Numeric_ = nullptr;

    bool initialize_capacitors(Matrix& mObj);
    void factorize(Matrix& mObj);
    bool solve_step(Matrix& mObj);
    void setup(Input& iObj, Matrix& mObj);
    struct LineHistory;
    void trans_sim(Matrix& mObj);
    void setup_b(Matrix& mObj, int64_t i, double step, const LineHistory& history, double factor = 1);
    void reduce_step(Input& iObj, Matrix& mObj);

    void handle_cs(Matrix& mObj, double& step, const int64_t& i);
    void handle_resistors(Matrix& mObj, double& step);
    void handle_inductors(Matrix& mObj, double factor = 1);
    void handle_capacitors(Matrix& mObj);
    void handle_jj(Matrix& mObj, int64_t& i, double& step, double factor = 1);
    void handle_vs(Matrix& mObj, const int64_t& i, double& step, double factor = 1);
    void handle_ps(Matrix& mObj, const int64_t& i, double& step, double factor = 1);
    void handle_ccvs(Matrix& mObj);
    void handle_vccs(Matrix& mObj);
    void handle_tx(Matrix& mObj, const int64_t& i, const LineHistory& history, double factor = 1);

  public:
    Results results;

    Simulation(Input& iObj, Matrix& mObj);
};
} // namespace JoSIM
#endif // JOSIM_SIMULATION_HPP
