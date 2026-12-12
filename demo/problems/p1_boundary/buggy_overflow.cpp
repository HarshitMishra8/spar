// BUG: sum of leg costs stored in int, overflows when the total exceeds 2^31-1
#include <bits/stdc++.h>
using namespace std;
int main(){
    int n; scanf("%d",&n);
    vector<int> a(n);
    for(auto &x:a) scanf("%d",&x);
    int sum=0, mx=0;
    for(int i=0;i+1<n;i++){
        int d=abs(a[i]-a[i+1]);
        sum+=d; mx=max(mx,d);
    }
    printf("%d\n",sum-mx);
}