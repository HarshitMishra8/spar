#include <bits/stdc++.h>
using namespace std;
int main(){
    int n; cin>>n;
    vector<long long> a(n);
    for(auto &x:a) cin>>x;
    long long best=0;
    for(int mask=0;mask<(1<<n);mask++){
        bool ok=true; long long s=0; int last=-100;
        for(int i=0;i<n;i++) if(mask>>i&1){
            if(i-last<3){ok=false;break;}
            s+=a[i]; last=i;
        }
        if(ok) best=max(best,s);
    }
    cout<<best<<"\n";
}