# 配置 DFS 权限组与访问规则

[返回文件存储HDFS产品入口](knowledge://clouds/aliyun/products/dfs/dfs.md)。

`ALIYUN::DFS::AccessGroup` 用于创建权限组，权限组承载 `ALIYUN::DFS::AccessRule` 访问规则。操作前先确定复用已有权限组，还是在同一 ROS 模板新建权限组并配置规则；两种方式取得 `AccessGroupId` 的来源不同。

## 何时新建或复用

- **同栈新建并授权**：声明 `AccessGroup` 与 `AccessRule`，让规则的 `AccessGroupId` 引用新建权限组的输出。专有网络环境将 `NetworkType` 设为 `VPC`，经典网络使用 `Classic`。
- **复用已有权限组**：由调用方提供权限组资源 ID，规则的 `AccessGroupId` 通过 `Ref` 引用该字符串参数；不要为了取得 ID 再创建一个权限组。
- **只创建权限组**：未要求访问规则、文件系统或挂载点时，不添加对应资源。

## 创建前的网络与属性决策

依据[官方 AccessGroup 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dfs-accessgroup#concept-31b4ee1)：

- `NetworkType` 为可选字符串，但**不允许更新**，取值为 `VPC`（专有网络）或 `Classic`（经典网络）。创建前应按长期网络环境选定，不能把名称或描述的可更新能力推广到网络类型。
- 不要假定省略 `NetworkType` 时的默认网络；需要省略时，先查询目标环境的官方 schema。
- `AccessGroupName` 与 `Description` 均为可选字符串且允许更新，不是创建权限组的必填项。名称长度、字符规则和唯一性要求应查询官方资源文档及目标环境的 schema，不根据局部示例拼出校验白名单。
- 场景参数可以进一步收窄合法输入，例如仅允许 `VPC`；这是模板调用约束，不表示权限组产品只支持 `VPC`。

完整属性定义和 JSON/YAML 示例见上述官方文档；需要核对当前环境时，查询 `GetResourceType` 的 `ResourceType=ALIYUN::DFS::AccessGroup`。

## 同栈依赖与输出引用

权限组的 `Fn::GetAtt` 返回属性为 `AccessGroupId`。同栈访问规则或挂载点的必填属性 `AccessGroupId` 应直接取得该输出，局部表达式为：

```json
"AccessGroupId": {
  "Fn::GetAtt": ["<AccessGroupLogicalId>", "AccessGroupId"]
}
```

`<AccessGroupLogicalId>` 应替换为同一模板中权限组资源的实际逻辑 ID。需要把权限组 ID 作为模板输出时，`Outputs` 中对应输出的 `Value` 使用同一个 `Fn::GetAtt` 表达式；不能改用文件系统逻辑 ID 或 `FileSystemId`。复用已有权限组时则改为 `{"Ref": "<AccessGroupIdParameter>"}`，两种来源不要混用。本页只核实 `Fn::GetAtt` 返回 `AccessGroupId`，不要在未核实 `Ref` 返回值时把 `Ref` 权限组资源当作等价写法。

若权限组采用条件创建，引用它的访问规则、挂载点及权限组 ID 输出也应处于一致的条件控制下，避免在权限组未创建时仍解析引用。

## 访问规则配置

依据[官方 AccessRule 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dfs-accessrule#concept-41e995d)，以下属性均位于 `Properties` 下：

- `AccessGroupId` 为必填 string，取权限组资源 ID。同栈权限组使用上述 `Fn::GetAtt`，已有权限组使用参数 `Ref`。
- `NetworkSegment` 为必填 string，用于指定授权网段，已核实长度上限为 100；具体格式应在配置前按官方定义核对。
- `RWAccessType` 为必填 string：`RDWR`（读写，默认语义）或 `RDONLY`（只读）。默认值说明不取消 ROS 必填属性的显式配置要求。
- `Description` 可选；`Priority` 为可选 number，范围 1~100。同一授权对象匹配多条规则时，生效规则与优先级有关；依赖该行为前应按官方原文核对完整排序语义。
- 创建后可通过 `Fn::GetAtt` 获取 `AccessRuleId`，不要与权限组的 `AccessGroupId` 混用。完整属性与示例见上述官方文档。

## 依赖与易错边界

- 已核实的 `AccessRule` 属性通过 `AccessGroupId` 关联权限组，不包含 `FileSystemId`；不要把文件系统输出直接传给访问规则，也不要凭产品关系添加直接文件系统引用。
- 文件系统与权限组的网络绑定由 `ALIYUN::DFS::MountPoint` 完成：挂载点分别通过 `FileSystemId` 与 `AccessGroupId` 引用两类资源，不得在 `AccessGroup` 或 `AccessRule` 中自行添加绑定字段。创建前的网络决策、可更新边界与输出见[为 DFS 文件系统创建挂载点](knowledge://clouds/aliyun/products/dfs/mount-point.md)。
- `AccessGroupId`、`AccessRuleId`、`FileSystemId`、`MountPointId` 是四种不同输出。回读时应同时核对被引用资源的 `Type`、逻辑 ID 和输出属性名，不能只检查表达式使用了 `Fn::GetAtt`。
- 文件系统自身的选型与 `FileSystemId` 输出见[规划 DFS 文件系统](knowledge://clouds/aliyun/products/dfs/file-system.md)。
