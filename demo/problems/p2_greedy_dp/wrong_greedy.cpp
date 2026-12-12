// BUG: greedy picks the largest remaining field first, which can block two better fields
#include <bits/stdc++.h>
using namespace std;
int main(){
    int n; scanf("%d",&n);
    vector<long long> a(n);
    for(auto &x:a) scanf("%lld",&x);
    vector<int> idx(n); iota(idx.begin(),idx.end(),0);
    sort(idx.begin(),idx.end(),[&](int x,int y){return a[x]>a[y];});
    vector<bool> blocked(n,false);
    long long ans=0;
    for(int i:idx){
        if(blocked[i]) continue;
        ans+=a[i];
        for(int j=max(0,i-2);j<=min(n-1,i+2);j++) blocked[j]=true;
    }
    printf("%lld\n",ans);
}