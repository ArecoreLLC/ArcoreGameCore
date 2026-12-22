#include "../TimedStacks.h"
#include <cassert>
#include <limits>
int main() {
 GameCore::TimedStacks s;
 assert(s.Count(0)==0); assert(!s.Add(-1,5,3));
 assert(s.Add(10,5,3)); assert(s.Add(11,5,3)); assert(s.Count(15)==2);
 assert(s.Add(12,5,3)); assert(s.Add(13,5,3)); assert(s.Count(17)==3);
 assert(!s.Add(12,5,3)); assert(!s.Add(14,0,3)); assert(!s.Add(14,5,0));
 assert(!s.Add(1e308,1e308,3)); assert(!s.Add(std::numeric_limits<double>::quiet_NaN(),5,3));
 assert(s.Count(18)==0); assert(s.Add(18,5,3)); assert(s.Consume(18)==1); assert(s.Consume(18)==0);
 assert(s.Add(19,5,3)); assert(s.Consume(18)==0); assert(s.Count(19)==1);
 s.Reset(); assert(s.Add(0,1,3)); assert(s.Consume(1)==0);
 // A short combo and a long, refreshed status share the same contract.
 assert(s.Remaining(1)==0 && s.Add(2,.25,1));
 assert(s.Remaining(1.99)==0 && s.Remaining(2.125)==.125);
 assert(s.Remaining(2.25)==0 && s.Remaining(200)==0);
 assert(s.Add(2.125,60,1) && s.Remaining(2.125)==60);
 assert(s.Remaining(std::numeric_limits<double>::quiet_NaN())==0);
 assert(s.Remaining(std::numeric_limits<double>::infinity())==0);
 assert(!s.Add(2.25,-1,1) && s.Remaining(3.125)==59);
 assert(s.Consume(3.125)==1 && s.Remaining(3.125)==0);
 assert(s.Add(4,1,2)); s.Reset(); assert(s.Remaining(4)==0);
}
