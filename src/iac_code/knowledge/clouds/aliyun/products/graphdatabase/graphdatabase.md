# 图数据库 GDB（GraphDatabase）

图数据库 GDB 是支持 Property Graph 图模型的在线图数据库服务，用点、边和属性存储高度连接的数据并做实时查询，常见场景包括社交网络、欺诈检测、推荐引擎、知识图谱与网络/IT 运维（[什么是图数据库 GDB](https://help.aliyun.com/zh/gdb/product-overview/what-is-gdb)）。Gremlin 与 OpenCypher 的兼容性按内核版本区分，迁移或选型时先确认目标实例的内核版本（[不同内核版本的功能与差异](https://help.aliyun.com/zh/gdb/product-overview/kernel-versions)）。

应用连接实例使用的是实例内创建的数据库账号，不是阿里云账号或 RAM 用户（[账号说明](https://help.aliyun.com/zh/gdb/user-guide/account-overview/)）。本页聚焦两类账号 ROS 资源：`ALIYUN::GraphDatabase::Account` 负责创建并随栈管理账号，`DATASOURCE::GraphDatabase::Account` 负责只读查询已有账号。

## 核心选型

- **新建并随栈管理账号**：用 `ALIYUN::GraphDatabase::Account`。账号名、密码和所属实例是必填输入，服务端取值规则与变更边界见[新建与维护 GDB 账号](knowledge://clouds/aliyun/products/graphdatabase/manage-account.md)。
- **复用或回读已有账号**：用 `DATASOURCE::GraphDatabase::Account`。它不创建、不修改账号，目标实例和账号必须已存在；刷新策略与同栈依赖顺序见[查询已有 GDB 账号](knowledge://clouds/aliyun/products/graphdatabase/query-existing-account.md)。
- **实例本身**：两类账号资源都不创建 GDB 实例。复用栈外实例时由调用方提供实例 ID；同栈创建实例时用 `ALIYUN::GraphDatabase::DbInstance`，其网络、规格与前提按[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-graphdatabase-dbinstance)核对，不要由账号资源推断。
- **密码不可回读**：密码只是创建资源的输入，两类资源都没有密码类输出；查询已有账号不能取回密码。

## 会改变设计的约束

- 账号名与密码有 GDB 服务端规则；官方 ROS 属性表的约束列为“无”不等于无限制，具体规则见账号专题。
- 创建资源只有 `AccountPassword` 允许更新，`AccountName`、`DbInstanceId`、`AccountDescription` 不允许更新；改名、换实例或改描述不能按原地更新处理。
- 数据源默认不刷新：`RefreshOptions` 默认 `Never`，需要每次更新栈都重读账号信息时显式写 `Always`。
- 同栈“先创建后查询”且数据源输入来自参数或字面值时，需要显式 `DependsOn`；若引用已建立隐式依赖则不必重复声明，判定见查询专题。
- 两类资源的可引用输出均为 `AccountName`、`AccountDescription`、`AccountType`，通过 `Fn::GetAtt` 从各自逻辑 ID 读取。`AccountType` 的取值语义和 `Ref` 返回内容未在官方页展开，需要时用 ROS `GetResourceType`（参数 `ResourceType`）或官方资源定义核对，不臆造。

## 操作边界

- 只写必填属性和用户明确要求的可选属性；用户以文字指定的取值即使等于服务默认值，也要显式写入对应 ROS 属性。
- 账号创建成功不等于应用可连接；白名单、网络、数据导入和登录是独立步骤（[入门概览](https://help.aliyun.com/zh/gdb/getting-started/use-a-gdb-instance)）。
- 文档与 schema 核对不替代云端校验（如 `ValidateTemplate`）和实际部署；库存、配额、权限与运行时健康需另行确认。

## 相关页面

- 产品索引：[knowledge://clouds/aliyun/products/index.md](knowledge://clouds/aliyun/products/index.md)
- ROS 模板结构与校验：[knowledge://clouds/aliyun/products/ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 参数规范（`NoEcho`、`AssociationProperty`、Label、分组）：[knowledge://clouds/aliyun/products/ros/template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)
