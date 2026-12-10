# 智能接入网关 SAG 产品入口

智能接入网关（Smart Access Gateway，SAG）是阿里云基于 SD-WAN 的一站式上云接入方案，用于企业站点和终端经 Internet 就近加密接入阿里云，并支撑广域网接入与云网融合。产品提供硬件 CPE、镜像 vCPE 和 App 三种形态。本入口覆盖模板生成与复核中的 `ALIYUN::SAG::ACL` 与 `ALIYUN::SAG::App`，并说明二者与规则、绑定资源的关系；产品定位与形态依据见[什么是智能接入网关](https://help.aliyun.com/zh/sag/product-overview/what-is-sag)。

## 核心选型

- 固定站点接入：本地 IDC、分支或门店上云时，在硬件 CPE 与镜像 vCPE 之间选择；不要用 App 实例替代站点出口设备。适用对象与边界见 [SAG 产品形态与选型](knowledge://clouds/aliyun/products/sag/product-forms.md)。
- 终端接入：电脑、手机等移动办公终端需要客户端账号、流量配额与预付费订阅时，使用 `ALIYUN::SAG::App` 创建 SAG APP 实例。订购、支付与输出选择见 [创建 SAG APP 客户端接入实例](knowledge://clouds/aliyun/products/sag/app-instance.md)。
- 访问控制：需要为 SAG 流量建立 ACL 规则载体时，使用 `ALIYUN::SAG::ACL`。命名、规则与绑定顺序见 [配置 SAG 访问控制](knowledge://clouds/aliyun/products/sag/access-control.md)。

## 关键约束与操作判断

- `ALIYUN::SAG::App` 按预付费订购交付，客户端账号配额、流量配额、订阅时长与自动支付都会改变交付结果；具体取值与支付决策见[创建 SAG APP 客户端接入实例](knowledge://clouds/aliyun/products/sag/app-instance.md)。
- `ALIYUN::SAG::ACL` 的 `Name` 必填，命名不满足官方约束会导致创建失败；完整规则见[配置 SAG 访问控制](knowledge://clouds/aliyun/products/sag/access-control.md)。
- App 与 ACL 没有父子属性或自动挂载关系。需要访问控制时，先创建或复用 ACL，再由规则与绑定资源显式引用 `AclId` 与 `SmartAGId`；仅创建 ACL 或 App 不等于访问控制已生效。
- 复用与同栈创建的取舍、条件创建时的引用边界，分别在对应专题页说明。
- 字段超出本入口覆盖时，先查询目标资源官方 schema；不要把常见示例当成完整枚举或校验白名单。

## 官方来源

- 智能接入网关产品文档：<https://help.aliyun.com/zh/sag/>
- 什么是智能接入网关：<https://help.aliyun.com/zh/sag/product-overview/what-is-sag>
- `ALIYUN::SAG::ACL` 资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-acl>
- `ALIYUN::SAG::App` 资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-app>
- 相关规则与绑定资源：见[配置 SAG 访问控制](knowledge://clouds/aliyun/products/sag/access-control.md)。
