# 创建 RUM 应用

[返回应用实时监控服务 ARMS 产品入口](knowledge://clouds/aliyun/products/arms/arms.md)

`ALIYUN::ARMS::Rum` 是栈管理的创建型资源，用于创建真实用户监控（RUM）应用。适合需要把应用创建、输出属性和后续更新纳入同一资源栈的场景；已有应用只需要读取信息时，不应使用本资源重建（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-arms-rum#concept-6366590)）。

## 何时采用

- 需要为 Web、小程序、iOS 或 Android 应用创建新的 RUM 应用，并希望其生命周期由 ROS 栈管理。
- 目标端型能对应 `SiteType` 资源定义中给出的取值：`web`、`miniapp`、`ios`、`android`。
- 已有应用只需要读取属性时，本资源不是查询入口；已知目标为 XTrace 应用时，见[查询已有 XTrace 应用](knowledge://clouds/aliyun/products/arms/query-xtrace-app.md)，其他数据源类型先核对官方资源目录。

## 依赖与前提

- 本资源不需要先创建 `ALIYUN::ARMS::RetcodeApp` 或 `DATASOURCE::ARMS::XTraceApp`；跨资源引用判断见[产品入口](knowledge://clouds/aliyun/products/arms/arms.md)。
- ARMS 服务开通、账号权限和目标地域服务可用性属于部署前提；模板结构正确不代表这些前提已满足。
- `RealRegionId` 官方摘要说明可留空或设置为华东 2 金融云（China East 2 Finance），但未给出具体取值字符串。需要填写时先核对 ROS 资源定义，不得猜测其他取值。

## 配置决策

- `AppName` 必填，最长 64 字符。通过模板参数传入时，参数长度约束应与该字段上限对齐，避免模板校验通过而资源字段超限。
- `SiteType` 必填，取值应逐字匹配资源定义；`android` 场景还必须提供 `PackageName`。其他端型没有业务要求时不要主动补齐 Android 包名。
- 可选能力按需启用：`Tags`（键值对列表，最多 20 项）、`ResourceGroupId`、`AppGroup`、`Description`、`Language`、`NickName`。`Source` 是保留参数，不主动填写。
- 可用返回属性为 `CdnDomain`、`Endpoint`、`Pid`。栈内引用这些值时使用 `Fn::GetAtt` 指向本资源，属性名不要替换成其他 ARMS 资源的返回字段。

## 易错边界

- `SiteType` 取值为小写，勿写成 `Web`、`miniApp` 等形式；Android 场景漏填 `PackageName` 会影响字段校验或创建。
- `Tags` 的嵌套字段名与完整结构未在官方摘要中展开；填写或解析前查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-arms-rum#concept-6366590)，不要从 API/SDK 参数名推断。
- `AppName` 的 64 字符限制只适用于本资源，不能迁移为其他 ARMS 资源名称字段的约束。
- 未覆盖字段或版本差异以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-arms-rum#concept-6366590)为准。
