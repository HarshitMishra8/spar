// BUG: initialises the largest leg from a[1]-a[0], which reads past the array when n=1
#include <bits/stdc++.h>
using namespace std;
long long a[200005];
int main(){
    int n; scanf("%d",&n);
    for(int i=0;i<n;i++) scanf("%lld",&a[i]);
    long long sum=0, mx=llabs(a[1]-a[0]);
    for(int i=0;i+1<n;i++){
        long long d=llabs(a[i]-a[i+1]);
        sum+=d; mx=max(mx,d);
    }
    printf("%lld\n",sum-mx);
}