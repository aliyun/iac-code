# 创建前端监控应用

[返回应用实时监控服务 ARMS 产品入口](knowledge://clouds/aliyun/products/arms/arms.md)

`ALIYUN::ARMS::RetcodeApp` 是栈管理的创建型资源，用于创建前端监控/浏览器监控应用。适合需要由栈管理前端监控应用生命周期并输出应用标识的场景；如果只是读取已有 XTrace 应用，应使用数据源而不是创建替代应用（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-arms-retcodeapp#concept-2478123)）。

## 何时采用

- 目标是在栈内创建前端监控应用，而不是修改或查询已有应用。
- 端型能对应 `RetcodeAppType` 已核对资料中列出的常见示例：`web`、`weex`、`mini_dd`、`mini_alipay`、`mini_wx`、`mini_common`。各取值的业务语义未在摘要中展开；小程序端、端框架或接入方式有特殊要求时，先核对官方资源定义。
- 目标地域能被本资源接受。已核对资料列出的 `RegionId` 常见示例为 `cn-hangzhou`、`ap-southeast-1`，并标注默认 `cn-hangzhou`；完整支持地域以官方资源定义为准，不要把示例清单当成 ARMS 产品全局地域限制。

## 依赖与前提

- 本资源不需要先创建 `ALIYUN::ARMS::Rum` 或 `DATASOURCE::ARMS::XTraceApp`；跨资源引用判断见[产品入口](knowledge://clouds/aliyun/products/arms/arms.md)。
- ARMS 服务开通、目标地域服务可用性和账号权限属于部署前提；模板结构正确不代表这些前提已满足。
- 其他字段、可选字段或版本差异以官方资源定义为准；本页只保留影响选型和配置判断的必填字段。

## 配置决策

- `RegionId`、`RetcodeAppName`、`RetcodeAppType` 均必填，并由调用方显式提供。`RegionId` 决定应用创建地域；用户指定取值时逐字写入，不因资源栈部署在其他地域而改写。
- `RetcodeAppName` 的长度和字符约束未在已核对资料中给出。需要设置参数级约束时先查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-arms-retcodeapp#concept-2478123)，不要沿用 `Rum` 的 64 字符上限，也不要自拟规则。
- `RetcodeAppType` 按被监控端选择。若用参数收窄取值，先核对官方完整定义，避免参数校验通过但资源不接受。
- 可用返回属性为 `AppId`、`Pid`。输出时用 `Fn::GetAtt` 指向已声明资源，属性名不要替换成其他 ARMS 资源的返回字段。

## 易错边界

- `RegionId` 的已列示例是 `ALIYUN::ARMS::RetcodeApp` 的字段级约束，不是资源栈所在地域的自动映射，也不是 ARMS 产品全局地域清单。
- 创建成功后的 Agent/SDK 接入、站点配置和监控数据有效性属于产品操作与运行时验证，不在本资源字段约束内。
- 未覆盖字段或版本差异以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-arms-retcodeapp#concept-2478123)为准。
