# 块存储 EBS：云盘异步复制与容灾

块存储 EBS 通过异步复制将生产站点的主盘数据复制到其他可用区或其他地域的备盘；生产站点故障时，可将业务切换到灾备站点，保障业务连续性。单盘使用异步复制对，多块盘需要统一管理和一致恢复点时使用复制对一致性组。产品能力与容灾流程见[云盘容灾概述](https://help.aliyun.com/zh/ecs/user-guide/overview-8/)。ROS 声明复制关系、组成员关系或只读查询，不替代云盘兼容性、权限、库存、数据同步和切换状态检查。

## 按操作选择 ROS 资源

### 创建主盘到备盘的复制关系

`ALIYUN::EBS::DiskReplicaPair` 创建并管理一个异步复制对，不创建两端云盘。`DiskId`、`SourceZoneId` 定位主盘及生产可用区，`DestinationDiskId`、`DestinationRegionId`、`DestinationZoneId` 定位备盘及灾备站点，五项均为必填输入。复用已有云盘时由调用方提供 ID；同栈建盘时仍须单独声明云盘资源，并按其 schema 选择确实返回盘 ID 的引用。创建后通过 `ReplicaPairId` 输出标识复制对。

云盘前提、带宽、RPO、付费、标签和查询衔接见[创建与查询云盘异步复制对](knowledge://clouds/aliyun/products/ebs/create-and-query-disk-replica-pair.md)，字段定义见[官方 ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ebs-diskreplicapair#concept-0ab3310)。

### 查询一个已有复制对

`DATASOURCE::EBS::DiskReplicaPair` 按必填的 `Properties.ReplicaPairId` 查询一个已有复制对，不创建云盘或复制关系，也不接管外部关系。查询栈外对象时传入已有 ID；查询同栈对象时可引用托管资源的 `ReplicaPairId` 输出以形成依赖。只需要同栈新建复制对的输出时，直接读取托管资源即可，通常无需再声明数据源。`RefreshOptions` 控制栈更新时的数据源刷新，不是复制开关。

复用与同栈查询的选择、刷新策略和输出范围见[创建与查询云盘异步复制对](knowledge://clouds/aliyun/products/ebs/create-and-query-disk-replica-pair.md)，字段定义见[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-ebs-diskreplicapair)。

### 将复制对加入一致性复制组

`ALIYUN::EBS::DiskReplicaPairAddition` 建立复制对与复制对一致性组的成员关系，不是向复制对添加云盘，也不创建复制对或一致性组。`ReplicaGroupId` 定位目标组，`ReplicaPairId` 定位待加入的复制对；两者可来自已有对象，复制对 ID 也可取自同栈 `ALIYUN::EBS::DiskReplicaPair`。一致性组仍须先存在或由同栈资源提供，并保证先于成员关系就绪。

多盘一致恢复的采用条件、两个 ID 的必填性与依赖顺序、更新边界和输出范围见[将异步复制对加入一致性复制组](knowledge://clouds/aliyun/products/ebs/add-disk-replica-pair-to-group.md)，操作定义见[官方 ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ebs-diskreplicapairaddition#concept-08d537b)。

## 核心选型与关键约束

- **单盘保护或多盘一致恢复**：一个复制对保护一对主备盘；多块盘需要统一管理并恢复到同一时间点时，再采用一致性复制组，并核对组容量和站点支持条件。
- **先核对云盘前提**：一块云盘只能创建一个异步复制关系，启动复制后备盘只读。盘型、性能级别、容量、加密状态及其他操作限制会改变部署结论，创建前按创建专题和产品指南逐项核对。
- **按标识和资源类型取输出**：查询和加入组使用复制对 ID，不要拿云盘 ID 替代。`ALIYUN::EBS::DiskReplicaPairAddition` 仅输出 `ReplicaGroupId`、`ReplicaPairId`，不能套用复制对或数据源的输出清单。
- **只为已选能力配置属性**：预付费需要同时规划购买时长；带宽、RPO、资源组、标签和数据源刷新策略按实际需求设置，不为“补全”模板添加可选默认值。完整字符规则、标签项结构或资源 `Ref` 返回值不明确时，查目标环境的 ROS `GetResourceType` 或官方资源页，不从 API/SDK 字段名推断。
- **条件资源与输出保持一致**：按环境或模式启用资源时，在 `Conditions` 中定义条件；引用条件资源的输出也应使用相同 `Condition`。通用 `Ref`、`Fn::GetAtt` 和条件写法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)，具体任务指定的名称、参数绑定和取值不作为 EBS 的全局限制。
- **区分离线与云端结论**：模板可解析及字段、引用核对不证明地域和云盘组合受支持，也不证明库存、权限、前置状态、云端部署或容灾运行健康；这些结论需另行验证。
