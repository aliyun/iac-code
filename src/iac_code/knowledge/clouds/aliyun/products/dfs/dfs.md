# 文件存储HDFS（DFS）

文件存储HDFS用于创建通过 HDFS 协议访问的文件系统。原生 ROS 中，`ALIYUN::DFS::FileSystem` 创建文件系统，`ALIYUN::DFS::AccessGroup` 创建承载访问规则的权限组，`ALIYUN::DFS::AccessRule` 为授权网段设置读写或只读权限。应按实际需求选择资源，不因产品关系自动添加未要求的资源。

## 核心选型与资源依赖

### ALIYUN::DFS::FileSystem

用于创建 HDFS 文件系统。`ZoneId` 必填，部署前应结合目标地域的可用区与库存选择；容量、存储介质、数据冗余和吞吐模式会改变配置及条件必填项。创建后可通过 `Fn::GetAtt` 获取 `FileSystemId`。选型与属性边界见[规划 DFS 文件系统](knowledge://clouds/aliyun/products/dfs/file-system.md)，完整定义与示例见[官方 FileSystem 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dfs-filesystem#concept-42ccc82)。

### ALIYUN::DFS::AccessGroup

用于创建权限组，以承载访问规则。`NetworkType` 可选但创建后不允许更新，应按网络环境选择 `VPC`（专有网络）或 `Classic`（经典网络）；`AccessGroupName` 与 `Description` 均可选且允许更新。`Fn::GetAtt` 返回 `AccessGroupId`，可供模板输出或同栈访问规则引用。新建、复用及引用方式见[配置 DFS 权限组与访问规则](knowledge://clouds/aliyun/products/dfs/access-group.md)，完整定义与 JSON/YAML 示例见[官方 AccessGroup 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dfs-accessgroup#concept-31b4ee1)。

### ALIYUN::DFS::AccessRule

用于在权限组内创建访问规则。`AccessGroupId`、`NetworkSegment`、`RWAccessType` 必填，其中 `AccessGroupId` 必须取权限组的资源 ID，不能填 `FileSystemId`。同栈新建权限组时，应通过 `Fn::GetAtt` 引用其 `AccessGroupId`；访问规则自身的输出属性为 `AccessRuleId`。属性条件与引用片段见[配置 DFS 权限组与访问规则](knowledge://clouds/aliyun/products/dfs/access-group.md)，完整定义与示例见[官方 AccessRule 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dfs-accessrule#concept-41e995d)。

## 操作决策与易错边界

- **新建或复用权限组**：需要同栈创建并配置规则时，同时声明 `AccessGroup` 与 `AccessRule`；已有权限组则由调用方提供其资源 ID，通过参数 `Ref` 传给 `AccessRule.AccessGroupId`，无需重复创建。
- **条件创建保持一致**：权限组采用条件创建时，引用它的访问规则及权限组 ID 输出也应处于一致的条件控制下，避免引用未创建的资源。
- **场景限制不等于产品限制**：模板参数将 `AllowedValues` 限定为 `["VPC"]`，只表示该模板允许专有网络，不改变 `NetworkType` 官方定义中的 `VPC`/`Classic` 枚举。
- **绑定关系不得臆造**：权限组与文件系统的绑定字段尚未核实。需要显式绑定时，应查询官方 ROS 资源目录及相关资源的 `GetResourceType` schema，不得在 `AccessGroup.Properties` 中自行添加 `FileSystemId` 或其他关联属性。
- **区分三种 ID**：`FileSystemId`、`AccessGroupId`、`AccessRuleId` 分别属于文件系统、权限组和访问规则。回读引用时同时核对资源 `Type`、逻辑 ID 和输出属性名。

其他字段约束以官方资源文档或目标环境的 schema 为准；离线模板解析不代表云端校验、库存、权限或部署结果已验证。
