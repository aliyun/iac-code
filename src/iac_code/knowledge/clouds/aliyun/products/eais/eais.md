# 弹性加速计算实例 EAIS

EAIS（Elastic Accelerated Computing Instances）是阿里云提供的 IaaS 级弹性计算服务：将 CPU 与 GPU 等加速资源解耦，把加速资源附加到 ECS 等云服务器上，组合出面向推理等场景的加速实例形态，用于提高资源利用率并控制成本。产品定位见[什么是弹性加速计算实例 EAIS](https://help.aliyun.com/zh/eais/product-overview/what-is-eais)。EAIS 帮助中心入口标注为[文档停止维护](https://help.aliyun.com/zh/eais/)，新方案选型前应确认服务当前状态；ROS 字段与能力仍以当前官方资源 Schema 和产品文档为准。

## 核心选型

- 需要新的 EAIS 实例并由 ROS 堆栈管理其生命周期时，使用 `ALIYUN::EAIS::Instance`。先决定是否随实例创建 Notebook，再确认 EAIS 规格、安全组和交换机；创建路径、依赖与输出见[创建与查询 EAIS 实例](knowledge://clouds/aliyun/products/eais/create-and-query-eais-instance.md)，资源 Schema 见[ALIYUN::EAIS::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-instance)。
- 只读引用既有实例或复用已满足需求的实例时，使用 `DATASOURCE::EAIS::Instance`。它按 `InstanceId` 查询单个实例，不创建、不修改实例；堆栈外实例与同栈新建实例的取值来源见[创建与查询 EAIS 实例](knowledge://clouds/aliyun/products/eais/create-and-query-eais-instance.md)，资源 Schema 见[DATASOURCE::EAIS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-eais-instance)。
- 需要把 EAIS 实例绑定到 ECS 或 ECI 客户端实例时，使用 `ALIYUN::EAIS::ClientInstanceAttachment`。它只建立绑定关系，不创建 EAIS 实例或客户端实例；依赖与输出见[绑定 EAIS 到客户端实例](knowledge://clouds/aliyun/products/eais/bind-eais-to-client-instance.md)，资源 Schema 见[ALIYUN::EAIS::ClientInstanceAttachment](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-clientinstanceattachment)。

三类职责不重叠：创建用 `ALIYUN::EAIS::Instance`，查询用 `DATASOURCE::EAIS::Instance`，绑定用 `ALIYUN::EAIS::ClientInstanceAttachment`；不要用数据源或绑定资源代替创建。

## 操作判断

- 已有 EAIS 实例满足需求时优先复用：用 `DATASOURCE::EAIS::Instance` 读取属性，避免重复创建。同栈新建后需要查询或绑定时，用 `Fn::GetAtt` 引用 `ALIYUN::EAIS::Instance` 的 `InstanceId` 输出，让创建与使用的依赖由模板表达，避免手工传递 ID。
- 绑定关系单独决策：EAIS 实例与客户端实例可以都复用已有资源，也可以按模板设计同栈创建；`ALIYUN::EAIS::ClientInstanceAttachment` 只承担绑定，不承担实例创建属性。
- `SecurityGroupId`、`VSwitchId` 依赖已有安全组和交换机，可由调用方参数或同模板网络资源提供；EAIS 资源本身不默认创建这些网络资源。
- `InstanceType` 是 EAIS 独立规格体系，不能套用 ECS 实例规格。已核对 Schema 未给出完整可取值列表，部署前按目标地域的官方资源定义或产品文档确认可用性。

## 关键约束

- `ALIYUN::EAIS::Instance` 的 `CreateWithNotebook` 是必填 Boolean：`true` 时经 `CreateEaiJupyter` 创建带 Notebook 的实例，`false` 时经 `CreateEai` 创建；不能省略或写成字符串。
- `ALIYUN::EAIS::Instance` 与 `DATASOURCE::EAIS::Instance` 的 `Fn::GetAtt` 输出列表一致，绑定资源输出不同；`ZoneId` 是实例类资源的输出属性，不是已核实输入属性。
- `ALIYUN::EAIS::ClientInstanceAttachment` 的必填输入为 `ClientInstanceId`、`InstanceId`，输出仅 `ClientInstanceId`、`InstanceId`、`VSwitchId`，不要与实例类资源混用。
- 字段未覆盖、版本变化或语义冲突时，先按[字段核对与官方资料查询](knowledge://clouds/aliyun/products/eais/verify-fields-with-official-schema.md)核对官方来源，不要凭 API/SDK 参数或响应字段推断 ROS 属性。

## 通用导航

- [ROS 模板指南](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件部署、常用函数与 Outputs 的通用写法。
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数元数据、Label、分组与库存参数化。
- [产品索引](knowledge://clouds/aliyun/products/index.md)：产品归属不明确时先查。
