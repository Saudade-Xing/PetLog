# PetLog 宠记

和宠物一起长大的时间胶囊。每天的喂食、遛弯、玩耍、健康打卡都会点亮一颗星，星星逐步连成星座；疫苗驱虫到期提前提醒，体重趋势自动预警。

养宠物的人最怕两件事：忘了打疫苗驱虫，记不住它长大的样子。PetLog 把宠物日常变成一片星空：首页第一屏就是今天要做的事，短按一下完成打卡，记录不再是填表，而是陪它一起长大。

## 功能

- **今日打卡**：Feed / Walk / Play / Health 短按一键打卡，星星升起动画，长按看详情
- **星空星座**：每个星座 12–20 颗星位，打卡逐步点亮并连线，连满庆祝并开启新星座，旧星座可收藏切换
- **健康管理**：健康光环、体重曲线与变化预警、疫苗/驱虫分级提醒（7 天 / 3 天 / 当天）
- **宠物护照**：钱包式身份卡翻面，星星收藏、月度开支、备份导出
- **生活层**：常买食品库与补货提醒、食物安全查询（危险食物红标）、遛狗天气指数、换毛季护理、季节护理日历
- **多宠切换**、完全离线、横竖屏自适应（iPad 横屏双栏）

## 截图

| 首页 | 星空星座 | 健康 |
|---|---|---|
| ![Home](screenshots/home.png) | ![Stars](screenshots/stars.png) | ![Health](screenshots/health.png) |

| 护照 | 添加记录 | 选择星座 |
|---|---|---|
| ![Passport](screenshots/passport.png) | ![Add Record](screenshots/add-record.png) | ![Constellation](screenshots/constellation.png) |

## 技术栈

- SwiftUI（iOS / iPadOS），Swift Playground App Playground（.swiftpm），21 个 Swift 文件
- Charts 绘制体重曲线；UserNotifications 本地提醒；PhotosUI 选照片
- 本地持久化，完全离线，无第三方依赖、无网络请求、无需登录
- Liquid Glass 风格：毛玻璃卡片、极光渐变背景、spring 弹性动画、午夜星空深色模式

## 运行步骤

1. iPad 或 Mac 安装 Swift Playground（4.7 或更高版本；Xcode 亦可打开）
2. 下载本仓库的 `PetLog.swiftpm.zip` 并解压
3. 点击 `PetLog.swiftpm` 用 Swift Playground 打开
4. 点运行（▶），内置演示宠物 Mochi 与示例数据，开箱可体验；打卡两次即可亲手点亮新星

## 开发方式（AI 使用披露）

Vibe Coding：开发者以自然语言定义产品概念、页面设计与交互细节，ChatGPT 生成 SwiftUI 代码，Muse 辅助创意设计与迭代指令；开发者本人负责需求取舍、iPad 真机测试、问题定位与验收决策（短按打卡、星座系统、护照翻面优化均来自真机实测反馈）。

## 作者

邢津帆 · 武汉理工大学 船舶与海洋工程 2028届 · GitHub [@Saudade-Xing](https://github.com/Saudade-Xing)
