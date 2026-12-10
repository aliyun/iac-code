# 配置网段访问授权

本专题适用于 `ALIYUN::DFS::AccessRule` 的授权时机、权限组来源、网段与优先级决策和规则边界。字段约束核对自 [ALIYUN::DFS::AccessRule 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dfs-accessrule#concept-41e995d)；权限组和挂载点的产品行为另见官方文档。

## 何时采用

- 需要为指定 IP 地址或网段授予文件系统访问权限时，在权限组内创建 `ALIYUN::DFS::AccessRule`。调整授权对象或读写权限时，修改或重建访问规则，不需要改动 `ALIYUN::DFS::FileSystem`。
- 官方默认权限组允许任意 IP 以最高权限访问，且不支持删除或修改。生产环境应使用自定义权限组，按网段收紧授权，并用读写权限和优先级控制风险。
- 文件系统容量、介质、冗余或吞吐需要调整时，先进入 [创建文件系统与容量吞吐规划](knowledge://clouds/aliyun/products/dfs/create-file-system.md)，不在访问规则中表达这些需求。

## 依赖与权限组来源

- `AccessGroupId` 必填，取权限组（Access Group）的资源 ID；`AccessRule` 不含 `FileSystemId` 属性，不要把文件系统输出、文件系统名称或权限组名称填入该字段。
- 权限组是若干访问规则的集合。复用已有权限组时，由调用方提供权限组 ID，本栈只新增访问规则；适合权限组已由其他栈或控制台统一管理的场景。
- 需要同栈创建权限组或挂载点时，先核对官方 ROS 资源目录与 `GetResourceType` schema，确认资源类型、必填属性及其与挂载点或文件系统的绑定字段；这些配套资源不在已核实范围内，不得凭产品概念或 API 字段名虚构。
- 官方使用限制说明：每个账号在单个地域内最多创建 10 个权限组，每个权限组最多 100 条规则。多环境规划应先核对配额，避免把大量互不相关的授权集中在单个权限组中。

## 规则配置

- `NetworkSegment` 必填，表示授权地址。官方操作文档给出常见示例：单个 IP 地址 `10.1.1.123`，网段 `192.168.3.0/24`；这只是示例，不是完整格式枚举。ROS schema 已核实长度上限 100，完整校验以官方资源定义为准。
- `RWAccessType` 必填，取值 `RDWR`（默认，读写）或 `RDONLY`（只读）。只读作业选择 `RDONLY`，需要写入的作业选择 `RDWR`；按最小授权原则决定。
- `Priority` 可选，范围 1~100，1 为最高优先级。官方操作文档说明：同一授权对象匹配多条规则时，高优先级规则覆盖低优先级规则；重叠网段权限不同且优先级相同时，先配置的规则生效。应避免给重叠网段配置不同权限且相同优先级。
- `Description` 可选，用于说明规则用途。创建成功后可用 `Fn::GetAtt` 获取 `AccessRuleId`。

## 容易踩的坑

- 最常见错误是把 `AccessGroupId` 与 `FileSystemId` 混用；前者是权限组 ID，后者是文件系统 ID。
- `AccessGroupId`、`NetworkSegment`、`RWAccessType` 必填；即使 `RWAccessType` 的默认语义是 `RDWR`，ROS `Properties` 中仍需显式写入。
- 枚举大小写逐字使用：`RDWR`、`RDONLY`，不得改写大小写或自造同义词。
- `NetworkSegment` 的常见示例不能当作校验白名单；格式、掩码范围等未核实细节以官方资源定义或产品文档为准。
- 属性直接位于资源 `Properties` 下，无嵌套配置对象或列表项。

## 官方资料

- [ALIYUN::DFS::AccessRule 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dfs-accessrule#concept-41e995d)
- [管理权限组](https://help.aliyun.com/zh/hdfs/user-guide/manage-permission-groups)
- [文件存储HDFS版基本概念](https://help.aliyun.com/zh/hdfs/basic-concepts)
- [文件存储HDFS版快速入门](https://help.aliyun.com/zh/hdfs/quick-start-1)
- [产品使用限制与性能指标](https://help.aliyun.com/zh/hdfs/restrictions-on-use)
