import numpy as np
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit
import os
import tkinter as tk
from tkinter import messagebox

class mechanics: 
    def __init__(self, measurement_type: str, thermal_freqs_in_Hz: str, ringdown_freqs_in_Hz: str, modes: list, date: str, folder: str, ringdown_RBW = "1000", thermal_RBW = "0_1") -> None:
        match measurement_type:
            case "thermal":
                self.thermal_data = {}

                for mode, freq in zip(modes, thermal_freqs_in_Hz): 
                    #data = [np.loadtxt("C:\\Users\\au601136\\omlab\\mechanics\\"+folder+"\\"+mode+"\\Thermal C 02(1,1), "+freq+"Hz,1000Ave, RBW"+thermal_RBW+"Hz,940_9nm_2_7e-06mbar_0Vdc, "+date+"_00"+str(i)+".txt", skiprows=1) for i in range(1,6)]
                    data = np.loadtxt("C:\\Users\\au601136\\omlab\\mechanics\\"+folder+"\\"+mode+"\\"+mode+"_00"+str(0)+".csv", skiprows=22, delimiter=",")

                    self.thermal_data[mode] = data

            case "ringdown":
                self.ringdown_data = {}

                for mode, freq in zip(modes, ringdown_freqs_in_Hz):
                    data = [np.loadtxt("C:\\Users\\au601136\\omlab\\mechanics\\"+folder+"\\"+mode+"\\Ringdown C 02(1,1), "+freq+"Hz, 1000Ave, RBW"+ringdown_RBW+"Hz, 940-9nm_2e-07mbar_15Vdc, "+date+"_00"+str(i)+".txt") for i in range(1,6)]

                    self.ringdown_data[mode] = data

            case "both":
                self.thermal_data = {}
                self.ringdown_data = {}

                for mode, freq1, freq2 in zip(modes, thermal_freqs_in_Hz, ringdown_freqs_in_Hz): 
                    #data1 = [np.loadtxt("C:\\Users\\au601136\\omlab\\mechanics\\"+folder+"\\"+mode+"\\Thermal C 02(1,1), "+freq+"Hz,1000Ave, RBW"+thermal_RBW+"Hz,940_9nm_2_7e-06mbar_0Vdc, "+date+"_00"+str(i)+".txt", skiprows=1) for i in range(1,6)]
                    data1 = np.loadtxt("C:\\Users\\au601136\\omlab\\mechanics\\"+folder+"\\"+mode+"\\"+mode+"__00"+str(0)+".csv", skiprows=22, delimiter=",")

                    data2 = [np.loadtxt("C:\\Users\\au601136\\omlab\\mechanics\\"+folder+"\\"+mode+"\\Ringdown C 02(1,1), "+freq2+"Hz, 1000Ave, RBW"+ringdown_RBW+"Hz, 940-9nm_2e-07mbar_15Vdc, "+date+"_00"+str(i)+".txt") for i in range(1,6)]
                    print(mode+"   "+freq2)
                    self.thermal_data[mode] = data1
                    self.ringdown_data[mode] = data2

    def ringdown_Qs(self, modes: list, ringdown_frequencies: list, sample_name: str) -> dict:

        Qs_dict = {}

        for mode, freq in zip(modes, ringdown_frequencies):

            Qs = []

            for measurement in range(0,5):
                xdata = self.ringdown_data[mode][measurement][:,0] * 1e-3
                ydata = self.ringdown_data[mode][measurement][:,1]

                plt.figure(figsize=(15,5))
                plt.plot(xdata, ydata, "o", alpha=0.5, label="ringdown data")

                clicked_points = plt.ginput(2, timeout=-1, show_clicks=True)

                x1 = clicked_points[0][0]
                x2 = clicked_points[1][0]

                mask = (xdata >= x1) & (xdata <= x2)

                xfit = xdata[mask]
                yfit = ydata[mask]

                def ringdown_fit(t, m, B):
                    z = m*t + B 
                    return z

                popt, pcov = curve_fit(ringdown_fit, xfit, yfit)

                τ = -10 / (popt[0]*np.log(10)) # calculation from log (dBm) to linear
                Q = 2 * np.pi * float(freq.replace("-",".")) * τ 
                Qs.append(Q)

                xs_fit = np.linspace(x1,x2,1000)
                ys_fit = ringdown_fit(xs_fit, *popt)

                plt.plot(xs_fit, ys_fit, "-", lw=3, color="firebrick", label="linear fit: Q ~ %s" % str(round(Q,2)))
                plt.xlabel("time [s]")
                plt.ylabel("Intensity [dBm]")
                plt.title(mode+" ringdown "+str(measurement))
                plt.legend()

                save_dir = "C:\\Users\\au601136\\omlab\\mechanics\\"+sample_name
                filename = os.path.join(save_dir, mode+" ringdown "+str(measurement)+".png")

                plt.savefig(filename, dpi=300, bbox_inches="tight")
                print(os.path.abspath(filename))

                #plt.show()

            Qs_dict[mode] = {"measurement": np.mean(Qs),
                             "error": np.std(Qs)
                            }

        return Qs_dict

    def thermal_Qs(self, modes: list, thermal_frequencies: list, sample_name: str) -> dict:
        
        Qs_dict = {}
        root = tk.Tk()

        def thermal_fit(x, x0, Γ, B, A): ### try this or change the A param in p0
            S = A * (Γ / 2)**2 / ((x0 - x)**2 + (Γ/2)**2) + B
            return 10 * np.log10(S)

        for mode, freq in zip(modes, thermal_frequencies):

            Qs = []
            Ωs = []

            #for measurement in range(0,1):
            xdata = self.thermal_data[mode][:,0]
            #ydata = 10**(self.thermal_data[mode][:,1]/10)
            ydata = self.thermal_data[mode][:,1]

            while True: 
                fig, ax = plt.subplots(figsize=(15,5))
                ax.plot(xdata, ydata, "o", alpha=0.5, label="thermal data")

                clicked_points = plt.ginput(2, timeout=-1, show_clicks=True)

                x1 = clicked_points[0][0]
                x2 = clicked_points[1][0]

                mask = (xdata >= x1) & (xdata <= x2)

                xfit = xdata[mask]
                yfit = ydata[mask]

                if len(xfit) == len(yfit) and len(yfit) >= 2:
                    popt, pcov = curve_fit(thermal_fit, xfit, yfit, p0=[240894.701, 0.05, 0, 1.1e-11], maxfev=100000000) # float(freq.replace("-","."))

                    fit_error = np.sqrt(np.diag(pcov))

                    Γ = popt[1]
                    Ω0 = popt[0]
                    Γ_err = fit_error[1]
                    Ω0_err = fit_error[0]
                    Q = np.abs(Ω0 / Γ)
                    Q_error = np.abs(Ω0/Γ) * np.sqrt((Ω0_err/Ω0)**2 + (Γ_err/Γ)**2)

                    xs_fit = np.linspace(x1,x2,100000)
                    ys_fit = thermal_fit(xs_fit, *popt)

                    plt.close()
                    fig, ax = plt.subplots(figsize=(15,5))

                    ax.plot(xfit, yfit, "o", alpha=0.6, color="royalblue", label="data")
                    ax.plot(xs_fit, ys_fit, "-", lw=3, color="firebrick", label="thermal fit: Q ~ %s" % str(round(Q,2)))
                    
                    ax.set_xlabel("frequency [kHz]")
                    ax.set_ylabel("power [mW]")
                    ax.set_title(mode+" thermal")
                    plt.legend()
                    plt.show(block=False)

                    root.withdraw()

                    accept_fit = messagebox.askyesnocancel(message="Accept fit?")

                    if accept_fit == True:
                        #Qs.append(Q)
                        #Ωs.append(Ω0)
                        Qs_dict[mode] = {"measurement": Q,
                                                    "error": Q_error,
                                                    "center frequency": Ω0,
                                                    "center frequency error": Ω0_err
                                                }
                        save_dir = "C:\\Users\\au601136\\omlab\\mechanics\\" + sample_name
                        filename = os.path.join(save_dir, mode+" thermal.png")

                        plt.savefig(filename, dpi=300, bbox_inches="tight")
                        print(os.path.abspath(filename))
                        break
                    elif accept_fit == None:
                        plt.close()
                        break
                    else:
                        plt.close()

                else:
                    print("Dude!? I need at least 2 points to fit. Preferably more than that, but you gotta give me at least 2.....")
                    plt.close()

            #Qs_dict[mode] = {"measurement": np.mean(Qs),
            #                 "error": np.std(Qs),
            #                 "center frequency": np.mean(Ωs),
            #                 "center frequency error": np.std(Ωs)
            #                }
            
        return Qs_dict

    def ringdown_plot(self, modes: list, ringdown_frequencies: list, sample_name: str, structure_type: str, comsol_file=None, logscale=True) -> None:
        Qs_dict = self.ringdown_Qs(modes=modes, 
                                   ringdown_frequencies=ringdown_frequencies, 
                                   sample_name=sample_name) 

        Qs = [Qs_dict[mode]["measurement"] for mode in modes]
        Q_errors = [Qs_dict[mode]["error"] for mode in modes]
        frequencies = [float(freq.replace("-",".")) for freq in ringdown_frequencies]

        ys = np.linspace(0,max(np.array(Qs)+np.array(Q_errors)),1000)

        plt.figure(figsize=(15,5))
        plt.title("Ringdown")
        plt.errorbar(frequencies, Qs, yerr=Q_errors, color="firebrick", fmt="o", capsize=3, alpha=0.6)

        if structure_type == "drum":
            membrane_frequencies = []
            for n in range(10):
                for m in range(10):
                    freq = frequencies[0] * np.sqrt(n**2 + m**2) / np.sqrt(2)
                    membrane_frequencies.append(freq)

            for freq in membrane_frequencies:
                while freq < (frequencies[-1] + 10e3):
                    plt.plot([freq]*len(ys), ys, "--", color="black", alpha=0.4)

        if structure_type == "trampoline":
            if comsol_file == None:
                pass
            else:
                comsol = np.loadtxt(comsol_file, skiprows=5)
                simulated_frequencies = comsol[1][2:]
                for freq in simulated_frequencies:
                    plt.plot([freq*1e3]*len(ys), ys, "--", color="black", alpha=0.4)

        plt.xlabel("frequency [Hz]")
        plt.ylabel("Q")

        if logscale:
            plt.yscale("log")

        data_for_txt = np.column_stack((frequencies, Qs, Q_errors))
        save_path = "C:\\Users\\au601136\\omlab\\mechanics\\"+sample_name
        os.makedirs(save_path, exist_ok=True)
        filename = os.path.join(save_path, f"{sample_name}_ringdown.txt")
        np.savetxt(filename, data_for_txt, header="Frequency:\tQ-value:\tQ-error:", comments="")

        plt.show()

    def thermal_plot(self, modes: list, thermal_frequencies: list, sample_name: str, structure_type: str, comsol_file=None, logscale=True) -> None:
        Qs_dict = self.thermal_Qs(modes=modes, 
                                  thermal_frequencies=thermal_frequencies,
                                  sample_name=sample_name) 

        Qs = [Qs_dict[mode]["measurement"] for mode in modes]
        Q_errors = [Qs_dict[mode]["error"] for mode in modes]
        #frequencies = [int(freq) for freq in thermal_frequencies]
        frequencies = [Qs_dict[mode]["center frequency"] for mode in modes]
        frequencies_err = [Qs_dict[mode]["center frequency error"] for mode in modes]
        
        ys = np.linspace(0,max(np.array(Qs)+np.array(Q_errors)),1000)

        plt.figure(figsize=(15,5))
        plt.title("Thermal")
        plt.errorbar(frequencies, Qs, yerr=Q_errors, xerr=frequencies_err, color="royalblue", fmt="o", capsize=3, alpha=0.6)

        if structure_type == "drum":
            membrane_frequencies = []
            for n in range(10):
                for m in range(10):
                    freq = frequencies[0] * np.sqrt(n**2 + m**2) / np.sqrt(2)
                    membrane_frequencies.append(freq)

            for freq in membrane_frequencies:
                while freq < (frequencies[-1] + 10e3):
                    plt.plot([freq]*len(ys), ys, "--", color="black", alpha=0.4)

        if structure_type == "trampoline":
            if comsol_file == None:
                pass
            else:
                comsol = np.loadtxt(comsol_file, skiprows=5)
                simulated_frequencies = comsol[1][2:]
                for freq in simulated_frequencies:
                    plt.plot([freq*1e3]*len(ys), ys, "--", color="black", alpha=0.4)

        plt.xlabel("frequency [Hz]")
        plt.ylabel("Q")

        if logscale:
            plt.yscale("log")

        data_for_txt = np.column_stack((frequencies, Qs, Q_errors))
        save_path = "C:\\Users\\au601136\\omlab\\mechanics\\"+sample_name
        os.makedirs(save_path, exist_ok=True)
        filename = os.path.join(save_path, f"{sample_name}_thermal.txt")
        np.savetxt(filename, data_for_txt, header="Frequency:\tQ-value:\tQ-error:", comments="")

        plt.show()

    def thermal_ringdown_comparison(self, modes: list, thermal_frequencies: list, ringdown_frequencies: list, sample_name: str, structure_type: str, comsol_file=None, logscale=True) -> None:

        thermal_Qs_dict = self.thermal_Qs(modes=modes, 
                                          thermal_frequencies=thermal_frequencies,
                                          sample_name=sample_name) 

        thermal_Qs = [thermal_Qs_dict[mode]["measurement"] for mode in modes]
        thermal_Q_errors = [thermal_Qs_dict[mode]["error"] for mode in modes]
        thermal_frequencies = [int(freq) for freq in thermal_frequencies]

        ringdown_Qs_dict = self.ringdown_Qs(modes=modes, 
                                            ringdown_frequencies=ringdown_frequencies,
                                            sample_name=sample_name) 

        ringdown_Qs = [ringdown_Qs_dict[mode]["measurement"] for mode in modes]
        ringdown_Q_errors = [ringdown_Qs_dict[mode]["error"] for mode in modes]
        ringdown_frequencies = [int(freq) for freq in ringdown_frequencies]

        ys = np.linspace(0,max([max([Q+err for Q,err in zip(ringdown_Qs, ringdown_Q_errors)]), max([Q+err for Q,err in zip(thermal_Qs, thermal_Q_errors)])]),1000)

        plt.figure(figsize=(15,5))
        plt.title(sample_name+" Thermal/Ringdown")
        plt.errorbar(thermal_frequencies, thermal_Qs, yerr=thermal_Q_errors, color="royalblue", fmt="o", capsize=3, alpha=0.6, label="thermal")
        plt.errorbar(ringdown_frequencies, ringdown_Qs, yerr=ringdown_Q_errors, color="firebrick", fmt="o", capsize=3, alpha=0.6, label="ringdown")

        if structure_type == "drum":
            membrane_frequencies = []
            for n in range(10):
                for m in range(10):
                    freq = ringdown_frequencies[0] * np.sqrt(n**2 + m**2) / np.sqrt(2)
                    membrane_frequencies.append(freq)

            for freq in membrane_frequencies:
                while freq < (ringdown_frequencies[-1] + 10e3):
                    plt.plot([freq]*len(ys), ys, "--", color="black", alpha=0.4)

        if structure_type == "trampoline":
            if comsol_file == None:
                pass
            else:
                comsol = np.loadtxt(comsol_file, skiprows=5)
                simulated_frequencies = comsol[1][2:]
                for freq in simulated_frequencies:
                    plt.plot([freq*1e3]*len(ys), ys, "--", color="black", alpha=0.4)

        if logscale:
            plt.yscale("log")

        plt.xlabel("frequency [Hz]")
        plt.ylabel("Q")
        plt.legend()
        plt.show()

comsol_pad450_800MPa = r"C:\\Users\\au601136\\omlab\\mechanics\\450Pad_300-800MPa-modes.txt"

##################################### D1 (membrane with spacers) ######################################

D1_modes = ["1,1", "1,2", "2,1", "2,2", "2,3", "3,2", "3,3", "1,4", "4,1", "2,4", "3,4", "1,5", "5,1"]
D1_thermal_freqs = ["195024", "308127", "308540", "390010", "496938", "497416", "585000", "567926", "569047", "616148", "689598", "702346", "703814"]
D1_ringdown_freqs = ["195024", "308131", "308542", "390011", "496940", "497400", "585017", "567924", "569053", "616147", "689600", "702349", "703816"]

#D1 = mechanics(measurement_type="both", 
#               thermal_freqs_in_Hz = D1_thermal_freqs, 
#               ringdown_freqs_in_Hz = D1_ringdown_freqs,
#               modes = D1_modes,
#               folder = "20260909", 
#               ringdown_RBW="114"
#               structure_type="drum")

#D1.ringdown_Qs(modes=D1_modes, D1_ringdown_freqs, "D1")
#D1.thermal_Qs(D1_modes, D1_thermal_freqs, "D1")
#D1.ringdown_plot(D1_modes, D1_ringdown_freqs, "D1")
#D1.thermal_ringdown_comparison(modes=D1_modes, thermal_frequencies=D1_thermal_freqs, ringdown_frequencies=D1_ringdown_freqs, sample_name="D1")

#######################################################################################################
##################################### E1 (membrane with spacers) ######################################

E1_modes = ["1,1", "1,2", "2,1", "2,2", "2,3", "3,2", "3,3", "1,4", "4,1", "2,4", "4,2", "3,4", "4,3", "4,4"]
E1_thermal_freqs = ["195124", "308107", "308882", "390178", "496975", "497813", "585299", "567849", "569954", "616181", "617770", "689441", "690213", "780485"]
E1_ringdown_freqs = ["195128", "308110", "308886", "390180", "496980", "497819", "585302", "567852", "569957", "616184", "617773", "689429", "690217", "780490"]


#E1 = mechanics(measurement_type="both", 
#               thermal_freqs_in_Hz = E1_thermal_freqs, 
#               ringdown_freqs_in_Hz = E1_ringdown_freqs, 
#               modes = E1_modes, 
#               date="14-Sep-2026",
#               folder = "20260914"
#               structure_type="drum")

#E1.thermal_ringdown_comparison(modes=E1_modes, thermal_frequencies=E1_thermal_freqs, ringdown_frequencies=E1_ringdown_freqs, sample_name="test")

#######################################################################################################
####################################### C1 (450um trampoline) #########################################

C1_modes = ["mode0", "mode1", "mode2", "mode3", "mode4", "mode5", "mode6", "mode7", "mode8", "mode9", "mode10", "mode11", "mode12", "mode13", "mode14", "mode15", "mode16", "mode17"]

C1_thermal_freqs = ["28211", "50611", "102356", "133764", "153941", "161409", "179346", "185577", "202699", "210000", "220953", "231175", "235865", "237469", "280731", "286268", "288697", "289651"]

#C1 = mechanics(measurement_type="thermal", 
#               thermal_freqs_in_Hz=C1_thermal_freqs,
#               ringdown_freqs_in_Hz=[],
#               modes=C1_modes,
#               date="29-Sep-2026",
#               folder= "20260929"
#               structure_type="trampoline",
#               comsol_file=comsol_pad450_800MPa)

#C1.thermal_plot(modes=C1_modes, thermal_frequencies=C1_thermal_freqs, sample_name="C1")

#######################################################################################################
####################################### C2 (450um trampoline) #########################################

#C2_modes = ["mode1", "mode2", "mode3", "mode4", "mode5", "mode6", "mode7", "mode8", "mode9", "mode10", "mode11", "mode12", "mode13", "mode14", "mode15", "mode16", "mode17"]
#C2_thermal_freqs = ["51355", "102756", "102865", "136469", "161425", "162359", "185682", "185772", "221734", "236504", "237134", "276552", "286344", "289481", "340737", "341851", "342581"]
#C2_ringdown_freqs = ["51361", "102761", "102861", "136491", "161453", "162390", "185719", "185802", "221775", "236551", "237177", "276701", "286507", "289481", "342035", "342765", "343007"]

#C2_ringdown_freqs = ["102904-689", "102904-512", "102904-347"]

#freq = ["51415"]
#mode= ["mode2 102904.689kHz", "mode2 102904.512kHz", "mode2 102904.347kHz"]

C2_modes = ["mode12", "mode13","mode14", "mode15","mode16", "mode17","mode18"]
C2_freqs =  ["237494-5", "240923-864", "286852-76", "289822-308", "289902-888", "293562-651", "293640-052"]

C2 = mechanics(measurement_type="both",
               thermal_freqs_in_Hz=C2_freqs,
               ringdown_freqs_in_Hz=C2_freqs,
               modes=C2_modes,
               date="09-11-2026",
               folder="20261110",
               ringdown_RBW="10")

C2.thermal_ringdown_comparison(modes=C2_modes, 
                               thermal_frequencies=C2_freqs,
                               ringdown_frequencies=C2_freqs,
                               sample_name="C2_new",
                               structure_type="trampoline",
                               comsol_file=comsol_pad450_800MPa,
                               logscale=True)

#C2.ringdown_plot(modes=C2_modes,
#                ringdown_frequencies=C2_freqs,
#                sample_name="C2_new",
#                structure_type="trampoline",
#                comsol_file=comsol_pad450_800MPa,
#                logscale=True)

#C2_thermal = mechanics(measurement_type="thermal",
#               thermal_freqs_in_Hz=C2_thermal_freqs,
#               ringdown_freqs_in_Hz=C2_ringdown_freqs,
#               modes=C2_modes,
#               date="14-Oct-2026",
#               folder="20261014")

#C2.ringdown_plot(modes=mode,
#                          ringdown_frequencies=C2_ringdown_freqs,
#                          sample_name="C2_20261102",
#                          structure_type="trampoline",
#                          comsol_file=None)

#C2_thermal.thermal_plot(modes=C2_modes,
#                          thermal_frequencies=C2_thermal_freqs,
#                          sample_name="C2",
#                          structure_type="trampoline",
#                          comsol_file=comsol_pad450_800MPa)

#######################################################################################################










