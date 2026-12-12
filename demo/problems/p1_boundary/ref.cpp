#include <bits/stdc++.h>
using namespace std;
int main(){
    int n; scanf("%d",&n);
    vector<long long> a(n);
    for(auto &x:a) scanf("%lld",&x);
    long long sum=0, mx=0;
    for(int i=0;i+1<n;i++){
        long long d=llabs(a[i]-a[i+1]);
        sum+=d; mx=max(mx,d);
    }
    printf("%lld\n",sum-mx);
}