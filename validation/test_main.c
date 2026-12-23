#include <stdio.h>
#include <stdint.h>
uint64_t arith_mix(uint64_t,uint64_t,uint64_t);
int bitcount(uint64_t);
int64_t array_sum(const int64_t*,int64_t);
int64_t sum2d(const int32_t*,int64_t,int64_t);
uint64_t collatz(uint64_t);
int switch_case(int);
int ifelse_chain(int);
void vec_add(int32_t*,const int32_t*,const int32_t*,int64_t);
int64_t dot_product(const int32_t*,const int32_t*,int64_t);
void bubble_sort(int32_t*,int64_t);
long fib(long);
long call_chain(long);
int main(void){
  int64_t a[8]={5,-3,10,7,0,2,-8,1};
  int32_t m[12]={1,2,3,4,5,6,7,8,9,10,11,12};
  int32_t x[6]={9,4,7,1,8,2}, y[6]={1,2,3,4,5,6}, z[6];
  printf("arith_mix %llu\n",(unsigned long long)arith_mix(123456789ULL,987654321ULL,42ULL));
  printf("bitcount %d\n",bitcount(0xF0F0F0F0F0F0F0F0ULL));
  printf("array_sum %lld\n",(long long)array_sum(a,8));
  printf("sum2d %lld\n",(long long)sum2d(m,3,4));
  printf("collatz %llu\n",(unsigned long long)collatz(27));
  for(int i=-1;i<10;i++) printf("switch %d %d\n",i,switch_case(i));
  int t[]={3,50,500,5000,50000};
  for(int i=0;i<5;i++) printf("ifelse %d %d\n",t[i],ifelse_chain(t[i]));
  vec_add(z,x,y,6); for(int i=0;i<6;i++) printf("vec %d\n",z[i]);
  printf("dot %lld\n",(long long)dot_product(x,y,6));
  bubble_sort(x,6); for(int i=0;i<6;i++) printf("sort %d\n",x[i]);
  printf("fib %ld\n",fib(20));
  printf("chain %ld\n",call_chain(7));
  return 0;
}
