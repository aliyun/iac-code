# 规划并创建 SelectDB 实例

新建并管理单个 SelectDB 实例时使用 `ALIYUN::SELECTDB::DBInstance`，选型判据与专题路由见[云数据库 SelectDB 版](knowledge://clouds/aliyun/products/selectdb/selectdb.md)。字段、付费分支、参数接入、类型映射、条件创建与输出引用见[配置 SelectDB 实例约束与生效条件](knowledge://clouds/aliyun/products/selectdb/configure-instance.md)；本页维护规格、缓存、引擎版本、网络依赖与可选治理。报错与取值来源差异见[SelectDB 实例常见故障与配置排查](knowledge://clouds/aliyun/products/selectdb/troubleshooting.md)，密码、白名单与连接地址输入见[配置 SelectDB 访问与连接](knowledge://clouds/aliyun/products/selectdb/configure-access.md)，既有实例变更见[迁移 SelectDB 实例配置并保护既有实例](knowledge://clouds/aliyun/products/selectdb/migrate-configuration.md)。

## 规格、缓存与引擎版本

- **按计算需求定规格**：先把需求写成核数与内存，再按[ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)已核实的固定档位整档取 `DBInstanceClass`：`selectdb.g.xlarge`＝4 核 16GB、`selectdb.g.2xlarge`＝8 核 32GB、`selectdb.g.4xlarge`＝16 核 64GB（常见示例，不是完整枚举或校验白名单）。需求的核数与内存同时命中同一档位才取该档位串；计算资源只由规格串表达，资源定义没有单独的核数或内存属性，两者按档固定捆绑，不能拆开自定义或按比例插值，也不自造 `selectdb.g.8xlarge` 这类定义中未出现的规格串。
- **规格核对步骤**：需求核数与内存不能同时命中上述档位时不外推、不用相邻档位冒充，也不改写捆绑比例；调用 [`DescribeAllDBInstanceClass`（获取所有实例规格信息）](https://help.aliyun.com/zh/selectdb/api-selectdb-2023-05-22-describealldbinstanceclass) 查完整清单并对照资源定义核对档位写法，查不到匹配档位就保留未确认并回到需求侧确认。映射只说明核数与内存配比，不代表价格、性能或当前可售。
- **可售性核对时点**：可售性是部署取值时的核对项，不是写模板的前置条件。可用区、引擎版本或规格由调用方以参数传入、模板阶段没有具体取值时，不查可售也不为此调用接口或臆造取值，由调用方在确定部署取值前核对目标地域、可用区与引擎版本下该档位可售；调用方已给定具体档位与可用区并要确认可售时，按排查专题查证后再定值。两种情况都不把模板可解析当作可售证明。
- **规格生效条件**：`DBInstanceClass` 是创建时输入，官方属性表「允许更新」为否，改模板里的规格再更新资源栈不是受支持的变更途径；既有实例计算容量不足时按[迁移 SelectDB 实例配置并保护既有实例](knowledge://clouds/aliyun/products/selectdb/migrate-configuration.md)分诊产品侧变更途径或新建目标规格实例加迁移，不在原栈改规格或开启替换更新。
- **缓存**：`CacheSize`（integer）的取值边界与单位未确认状态见[配置 SelectDB 实例约束与生效条件](knowledge://clouds/aliyun/products/selectdb/configure-instance.md)；容量规划不要自行换算单位。
- **版本**：`EngineVersion` 必填 string，摘要称默认 `4.1` 但不免除显式赋值；可用版本以官方定义与可售性为准，不固化白名单（来源差异见排查专题）。

## 网络与依赖

复用已有网络时提供 `VpcId`、`VSwitchId`、`ZoneId` 并核对真实关系：交换机属于目标 VPC、其可用区与 `ZoneId` 一致；字符串非空或模板可解析不证明云端关系正确，网络匹配也不保证可售。同栈创建网络时声明实际使用的 `ALIYUN::ECS::VPC`、`ALIYUN::ECS::VSwitch` 等资源并用 `Ref` 传标识，引用形成隐式依赖且被引用资源必须已声明，约束按各自官方 schema；`ZoneId` 仍须显式提供，已有可用网络时不为引用形式重复创建。

## 可选治理

`Engine` 默认 `selectdb`，只在需要显式固定时设置；`ResourceGroupId` 需确认资源组与权限；`DBInstanceDescription` 用于备注；`Tags` 为对象列表，整体长度 1–20，每项 `Key` 必填、`Value` 可选。未明确要求时不补可选默认值。

## 校验边界

本地 JSON 解析与静态检查不等同 ROS `ValidateTemplate`，也不证明网络归属、规格可售、权限、配额、部署结果或连接正常。输入、类型或输出报错先按[配置 SelectDB 实例约束与生效条件](knowledge://clouds/aliyun/products/selectdb/configure-instance.md)的字段约束与「输出与条件创建」核对，不要先改网络或计费；核对无误仍报错再按[SelectDB 实例常见故障与配置排查](knowledge://clouds/aliyun/products/selectdb/troubleshooting.md)分诊。
