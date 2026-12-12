# 为 DFS 文件系统创建挂载点

[返回文件存储HDFS产品入口](knowledge://clouds/aliyun/products/dfs/dfs.md)。

`ALIYUN::DFS::MountPoint` 用于在指定网络中为 HDFS 文件系统创建挂载点并绑定权限组，是文件系统与权限组在网络上的绑定入口。需要为文件系统提供网络挂载入口并应用权限组时采用；只创建文件系统、权限组或访问规则时，不因产品关系自动添加挂载点。访问规则负责权限组内的网段授权，不能替代挂载点的文件系统绑定。

## 依赖资源与新建、复用选择

- **同栈新建依赖**：文件系统的 `FileSystemId` 与权限组的 `AccessGroupId` 分别通过各自资源的 `Fn::GetAtt` 取得，再传给挂载点的同名属性。文件系统选型见[规划 DFS 文件系统](knowledge://clouds/aliyun/products/dfs/file-system.md)，权限组配置见[配置 DFS 权限组与访问规则](knowledge://clouds/aliyun/products/dfs/access-group.md)。
- **复用已有依赖**：由调用方提供文件系统 ID 和权限组 ID 字符串参数，在 `FileSystemId`、`AccessGroupId` 中分别使用 `Ref`。不要为取得 ID 而重复创建文件系统或权限组。
- **分别选择来源**：文件系统与权限组可以分别同栈新建或复用，每个属性按对应依赖的实际来源选择一种引用方式。两个 ID 不能互换，也不能把 `AccessRuleId` 当作权限组 ID。
- **按需配置授权**：访问规则仍由 `ALIYUN::DFS::AccessRule` 单独创建；未要求规则时，不因存在权限组或挂载点而自动添加。

## 创建前固定的网络与文件系统

依据[官方 MountPoint 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dfs-mountpoint)，以下属性均位于 `Properties` 下：

- `FileSystemId` 为必填 string，且**不允许更新**，取文件系统资源 ID。需要更换文件系统时，不能依赖挂载点属性原地更新，应重新规划挂载点。
- `VpcId`（专有网络 ID）、`NetworkType`（网络类型）和 `VSwitchId`（交换机 ID）均为必填 string，且**不允许更新**。创建前应备齐目标网络的 ID，不按后续可原地修改网络或交换机来设计。
- 官方资源文档为 `NetworkType` 列出 `VPC`（专有网络）和 `Classic`（经典网络）。模板参数可通过 `AllowedValues: ["VPC"]` 等约束只接受专有网络，这是该模板的适用条件，不是对官方完整取值的改写；目标环境的 schema 还可能进一步收窄取值，部署前应核对。
- 必填要求不因局部示例省略字段或可能存在默认值而取消。未核实条件简化规则时，应显式提供全部必填项，不以网络名称推测 ID。

## 权限绑定、状态与描述

- `AccessGroupId` 为必填 string，取权限组资源 ID，**允许更新**。可在挂载点更新中调整权限组绑定，但不能省略该属性，也不能传入 `FileSystemId` 或 `AccessRuleId`。权限组 ID 可更新不代表文件系统或网络也能随之原地变更，权限组自身的 `NetworkType` 也仍受其不可更新约束。
- `Status` 为可选 string，允许更新：`Active` 表示启用挂载点，`Inactive` 表示停用挂载点。未核实默认状态时，不要依赖省略该属性后的启用状态。
- `Description` 为可选 string，允许更新，用于描述挂载点；未要求时不必为补齐字段而添加。长度等完整校验以官方资源定义和目标环境 schema 为准。

## 输出引用与条件控制

创建成功后，官方列明的输出属性为 `MountPointId`。模板需要导出挂载点 ID 时，在对应输出的 `Value` 中使用局部表达式：

```json
"Value": {
  "Fn::GetAtt": ["<MountPointLogicalId>", "MountPointId"]
}
```

将 `<MountPointLogicalId>` 替换为同一模板中挂载点资源的实际逻辑 ID。该表达式取得的是挂载点 ID，不是 `FileSystemId` 或 `AccessGroupId`；需要后两者时应分别引用文件系统或权限组的输出，不能改写属性名凑用。

挂载点采用条件创建时，其 `MountPointId` 输出应处于一致的条件控制下，避免未创建资源仍解析输出。若文件系统、权限组或网络资源也采用条件创建，还必须保证挂载点的生效条件覆盖这些依赖可用的前提，不能只核对挂载点自身的 `Condition`。完整属性定义和 JSON/YAML 示例见[官方 MountPoint 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dfs-mountpoint#concept-f27f98f)；离线模板解析不代表网络连通性、权限、库存或部署结果已验证。
