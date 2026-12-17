# 智能接入网关 SAG 产品入口

智能接入网关（Smart Access Gateway，SAG）是阿里云基于 SD-WAN 的一站式上云接入方案，用于企业站点和终端经 Internet 就近加密接入阿里云，并支撑广域网接入与云网融合。产品提供硬件 CPE、镜像 vCPE 和 App 三种形态。本入口覆盖模板生成与复核中的 `ALIYUN::SAG::ACL` 与 `ALIYUN::SAG::App`，并说明二者与规则、绑定资源的关系；产品定位与形态依据见[什么是智能接入网关](https://help.aliyun.com/zh/sag/product-overview/what-is-sag)。

## 核心选型

- 固定站点接入：本地 IDC、分支或门店上云时，在硬件 CPE 与镜像 vCPE 之间选择；不要用 App 实例替代站点出口设备。适用对象与边界见 [SAG 产品形态与选型](knowledge://clouds/aliyun/products/sag/product-forms.md)。
- 终端接入：电脑、手机等移动办公终端需要客户端账号、流量配额与预付费订阅时，使用 `ALIYUN::SAG::App` 创建 SAG APP 实例。订购、支付与输出选择见 [创建 SAG APP 客户端接入实例](knowledge://clouds/aliyun/products/sag/app-instance.md)；下单支付前先按该专题核对终端系统版本是否在官方支持范围内，超范围系统先核实再采购。
- 访问控制：需要为 SAG 流量建立 ACL 规则载体时，使用 `ALIYUN::SAG::ACL`；规则内容用 `ALIYUN::SAG::ACLRule` 配置，作用于网关实例用 `ALIYUN::SAG::ACLAssociation` 绑定。命名、规则与绑定顺序见 [配置 SAG 访问控制](knowledge://clouds/aliyun/products/sag/access-control.md)；把控制台或手工维护的存量配置迁移进栈时，复用与重建的取舍、改名与重建的区分、先建后切的保护顺序见 [迁移存量 SAG 访问控制](knowledge://clouds/aliyun/products/sag/migrate-acl.md)。

## 关键约束与操作判断

- `ALIYUN::SAG::App` 按预付费订购交付，客户端账号配额、流量配额、订阅时长与自动支付都会改变交付结果；具体取值、取值限制与支付决策见[创建 SAG APP 客户端接入实例](knowledge://clouds/aliyun/products/sag/app-instance.md)。
- `ALIYUN::SAG::ACL` 的 `Name` 必填，命名不满足官方约束会导致创建失败；完整规则见[配置 SAG 访问控制](knowledge://clouds/aliyun/products/sag/access-control.md)。
- 访问控制仅适用于 SAG 硬件实例与 SAG App 实例，App 侧功能默认不开放需先申请；一个网关实例只能关联 1 个 ACL（无法调整），绑定切换与回退都是排他动作，配额与规则匹配语义见[配置 SAG 访问控制](knowledge://clouds/aliyun/products/sag/access-control.md)。
- App 与 ACL 没有父子属性或自动挂载关系；规则与绑定须显式引用 `AclId` 与 `SmartAGId`，仅创建载体不等于访问控制生效，依赖与创建顺序见[配置 SAG 访问控制](knowledge://clouds/aliyun/products/sag/access-control.md)。
- 复用与同栈创建的取舍、条件创建时的引用边界，分别在对应专题页说明。
- 查询顺序：App 的必填属性集合、官方取值约束与两个返回值，ACL 的 `Name` 约束与 `AclId` 返回，以及规则、绑定资源的必填项，均已按官方资源定义核实并写入对应专题，直接采用，不要为这些已核实字段再发起 `GetResourceType` 元数据查询或网页抓取；只有专题未覆盖的字段才需要查证，先查目标资源官方 schema（链接见各专题与下文），不要把常见示例当成完整枚举或校验白名单。
- 查询遇临时失败（如域名解析失败、API 元数据暂不可用）属于可恢复的临时状况：同一查询最多重试一次，不要反复抓取同一 URL；已核实字段直接沿用本目录专题内容继续，未覆盖字段改查官方 schema 链接，仍无法核对时如实说明该字段未核实；不要据此判定 API 不受支持，也不要凭记忆补写字段。

## 官方来源

- 智能接入网关产品文档：<https://help.aliyun.com/zh/sag/>
- 什么是智能接入网关：<https://help.aliyun.com/zh/sag/product-overview/what-is-sag>
- 访问控制概述（适用形态、匹配原则与配额）：<https://help.aliyun.com/zh/sag/user-guide/acl-overview>
- `ALIYUN::SAG::ACL` 资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-acl>
- `ALIYUN::SAG::App` 资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-app>
- 相关规则与绑定资源：见[配置 SAG 访问控制](knowledge://clouds/aliyun/products/sag/access-control.md)。
