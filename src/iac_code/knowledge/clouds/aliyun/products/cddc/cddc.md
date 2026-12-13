# 云数据库专属集群 MyBase（CDDC）

云数据库专属集群 MyBase 以“专属主机组 + 组内主机”的方式交付数据库运行资源：主机组划定独享的主机与网络边界，在组层面体现引擎类型、主机与实例规模、CPU/内存/磁盘分配水位以及主机替换、开放权限等运维策略；主机按包年包月购买加入集群，再在其中运行指定数据库引擎。在阿里云 ROS 原生模板（`ROSTemplateFormatVersion` `2015-09-01`）中，本产品有两条入口：

- `ALIYUN::CDDC::MyBase`：下单包年包月主机，可指定镜像、登录方式、公网带宽与自定义初始化脚本，输出 `InstanceIds` 与 `OrderIds`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cddc-mybase)）。
- `DATASOURCE::CDDC::DedicatedHostGroup`：按 ID 只读查询**已存在**的专属主机组的引擎、网络、容量水位与分配策略，不创建主机组（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-cddc-dedicatedhostgroup)）。

本页只支撑模板编写与离线校验，不证明库存、配额、权限、部署结果或运行时健康；下列约束仅针对这两类 CDDC 资源，不据此删改模板中其他产品的资源。

## 核心选型

- 只想了解主机组现状（引擎、VPC、可用区列表、主机与实例数量、容量水位、运维策略）→ 只声明数据源，不要用创建型资源代替查询，见[复用与查询已有专属主机组](knowledge://clouds/aliyun/products/cddc/dedicated-host-group-reuse.md)。
- 要新增主机 → 声明 `ALIYUN::CDDC::MyBase`，按[规划主机下单与计费](knowledge://clouds/aliyun/products/cddc/mybase-ordering.md)补齐必填属性。
- 新建专属集群还是挂载已有主机组：`DedicatedHostGroupId` 是可选属性。省略即新建专属集群，不产生主机组依赖；填写则把主机挂到该主机组，主机组必须先存在（由既有资源提供或同栈先行创建）。“主机组先存在”不是 MyBase 的全局前置条件，“先查主机组再建集群”也只是典型用法之一，不构成必须搭配数据源的产品限制。
- 主机组由同栈其他资源创建 → 直接引用其 ID 输出或写 `DependsOn` 保证顺序，不必再挂数据源；数据源的额外价值是取回网络、容量等派生信息，取舍见复用专题。

## 会改变设计的关键约束

- 引擎：`Engine` 仅支持小写 `mysql`、`tair`，不支持其他引擎名或大小写变体。
- 计费：只有包年包月预付费，`Period` 按月订购（1–12 个月），没有按量付费路径；预付费别名与续费决策见[规划主机下单与计费](knowledge://clouds/aliyun/products/cddc/mybase-ordering.md)。
- 主机规格：`ECSClassList` 必填且是 list，官方约束恰好 1 个列表项；参数化时用 `Json` 参数引用。
- 网络与位置：`VpcId`、`VSwitchId`、`ZoneId`、`SecurityGroupId` 均必填；多个安全组写成逗号分隔的**单个字符串**，不是列表。
- 需要可核对的交付标识时用 `Fn::GetAtt` 取 `OrderIds` 或 `InstanceIds`；引用规则、类型匹配与校验步骤见[取值引用与模板校验](knowledge://clouds/aliyun/products/cddc/reference-and-validation.md)。
- 主机登录方式（密码 / 密钥对 / 镜像默认密码）互有排斥，镜像选择影响密码配置，见[配置主机登录、镜像与公网访问](knowledge://clouds/aliyun/products/cddc/host-login-and-image.md)。

## 专题导航

- [规划主机下单与计费](knowledge://clouds/aliyun/products/cddc/mybase-ordering.md)：预付费别名与时长范围、引擎与规格列表参数化、网络属性匹配、组织与放置、下单结果排查。
- [复用与查询已有专属主机组](knowledge://clouds/aliyun/products/cddc/dedicated-host-group-reuse.md)：查询与复用的取舍、刷新策略、输出用途分组与回填、挂载依赖的两种表达、条件开关与易错命名。
- [配置主机登录、镜像与公网访问](knowledge://clouds/aliyun/products/cddc/host-login-and-image.md)：密码与密钥对取舍、自定义镜像与初始化脚本、公网带宽、主机命名与批量后缀。
- [取值引用与模板校验](knowledge://clouds/aliyun/products/cddc/reference-and-validation.md)：`Ref` 与 `Fn::GetAtt` 的合法目标、输出选择、离线校验清单、网络受限时的降级、仍需查证的项。

字段与约束以上述官方资源定义及实时 `GetResourceType` schema 为准；标注“待确认”的条目表示离线摘要截断或未覆盖，使用前须到对应官方页面核实，不得虚构取值或部署能力。
