# 云原生分布式数据库 PolarDB-X（DRDS）产品入口

云原生数据库 PolarDB 分布式版（简称 PolarDB-X）是阿里云面向高吞吐、大存储、低延时、易扩展和超高可用需求研发的云原生分布式数据库（[官方产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)）。本入口覆盖官方摘要已核实的 PolarDB-X 1.0（DRDS）数据库对象资源：`ALIYUN::DRDS::DrdsDB` 在已有实例上创建数据库，`DATASOURCE::DRDS::DrdsDB` 按库名只读查询既有数据库。实例、账号、网络与底层存储的完整生命周期不在本入口推断；字段与输出边界见 [PolarDB-X 数据库能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)，复用、同栈创建与查询衔接见 [PolarDB-X 数据库创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。DRDS 是 PolarDB-X 1.0 在 ROS 类型名中的标识，本产品知识统一收录在本 polardbx 目录，没有单独的 drds 产品页，不必按类型名另找 `products/drds/` 路径。

## 核心选型

| 业务目标 | ROS 类型 | 关键前提 |
| --- | --- | --- |
| 在已有实例上创建数据库 | `ALIYUN::DRDS::DrdsDB` | 实例已存在，传入实例 ID |
| 只读查询已有数据库 | `DATASOURCE::DRDS::DrdsDB` | 数据库已存在，传入库名 |

- 数据库已由其他栈或控制台管理、本栈只需要读取属性时，只声明数据源，不要为查询而重复创建数据库。
- 数据库生命周期由本栈管理时，用创建资源；创建后需要查询属性时，先完成创建、再按同一库名查询，衔接细节见[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。
- 在已有实例上新建库时，先定拆分方式：大表分库分表用水平拆分，汇聚多个既有 RDS 库用垂直拆分；两者的判别条件、字段组合、数量上限与账号前提见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)。
- 读取库属性时，先核对[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)中的已核实返回值；不要凭属性名或资源类型猜测。
- 创建参数的逐项绑定、类型与必填表达（必填靠省略 `Default`，`Required` 仅是前端展示属性），密码等敏感值的传入方式、`NoEcho` 的官方支持范围，以及参数级 `AllowedValues` 须由调用方逐项列举取值的判据见[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。

## 关键边界

- 创建资源必填 `DrdsInstanceId`，指向已存在的实例；查询资源必填 `DrdsDatabaseName`，指向已存在的数据库。实例 ID、库名和底层 RDS 实例 ID 不能互相替代。
- `DATASOURCE::DRDS::DrdsDB` 的资源属性仅包含 `DrdsDatabaseName` 与 `RefreshOptions`，不要按 API/SDK 参数推断并添加实例 ID 等字段。
- 字段允许值、列表长度、返回属性与未确认项统一见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。
- 资料核对顺序：先读本入口与所链专题的已核实结论，仍有疑问再查对应官方资源文档或目标环境 `GetResourceType`；不要为已核实结论重复检索。
- 在线资料获取失败先分类再重试：网页抓取或文档检索报网络/域名解析错误时，属环境网络问题而非产品资料缺失，不要对同一地址反复重试；API 元数据查询报“临时不可用”时，属服务瞬时故障，短暂等待后原样重试一次，仍失败则按临时故障处理，不要把该 API 判为不受支持。两种情况都改用本目录已核实结论继续设计，未核实项以官方资源定义为查询入口。
- 本入口仅支撑产品选型、模板设计与离线结构判断，不表示实例库存、账号权限、部署可行性或运行时健康已经验证。

资料入口：[PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/) · [`ALIYUN::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) · [`DATASOURCE::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)。

相关 Wiki：[ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md) · [模板参数规范（AssociationProperty 等）](knowledge://clouds/aliyun/products/ros/template-parameters.md) · [产品知识导航](knowledge://clouds/aliyun/products/index.md)。
