#import <Foundation/Foundation.h>
#import <UIKit/UIKit.h>

extern UIViewController* makeLumenOverlay(void);

%hook UnityFramework

- (void)applicationDidBecomeActive:(id)app {
    %orig;
    static dispatch_once_t once;
    dispatch_once(&once, ^{
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 3 * NSEC_PER_SEC),
                       dispatch_get_main_queue(), ^{
            UIWindow *w = UIApplication.sharedApplication.windows.firstObject;
            UIViewController *vc = makeLumenOverlay();
            vc.view.backgroundColor = UIColor.clearColor;
            vc.view.frame = w.bounds;
            [w.rootViewController addChildViewController:vc];
            [w addSubview:vc.view];
            [vc didMoveToParentViewController:w.rootViewController];
        });
    });
}

%end
