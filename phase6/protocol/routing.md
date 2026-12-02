# Signal routing control
On each original GCD and AES design, set signal and clock routing layers to metal2-metal6 and run global_route -allow_congestion. Capture every net's guide changes, solve VDD before and after in the clean executable, and record tool rejection if the fixture cannot be routed. Apply no global-route parasitic estimation override.
