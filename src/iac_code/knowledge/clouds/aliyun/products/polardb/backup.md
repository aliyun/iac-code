# 为已有集群发起备份（Backup）

何时采用：用户明确要求对指定集群创建备份时阅读本页。该资源声明一次备份任务，不创建、不修改、不删除集群本身；目标集群须已存在或由同栈创建。常规编排不默认追加备份资源。


## ALIYUN::POLARDB::Backup（集群备份）

对指定 PolarDB 集群发起备份（声明一次备份任务）。该资源不创建、不修改、不删除集群本身，新建集群仍用 `ALIYUN::POLARDB::DBCluster`；目标集群须已存在（栈外既有，或由同栈 `DBCluster` 创建）。最小场景是复用既有集群：不声明 `DBCluster`，已有集群 ID 由调用方以 String 参数传入 `DBClusterId`；同栈新建集群时改用 `Fn::GetAtt` 取 `DBCluster` 资源的 `DBClusterId`，由属性引用形成隐式依赖，集群资源逻辑 ID 以用户指定为准。

属性（依据官方 ROS 资源页，字段名逐字保留，来源见本页「官方来源」）：

- `DBClusterId`（String，必填）：待备份集群的 ID，备份在该集群上执行。复用已有集群时用 `Ref` 引用已声明的集群 ID 参数；同栈集群用 `Fn::GetAtt` 取集群资源的 `DBClusterId` 返回属性。
- 本页仅确认上述必填属性；其他可选属性与其他部署模式的条件必填项未在本页确认，使用前按[模板引用规则与离线校验](knowledge://clouds/aliyun/products/polardb/template-rules.md)的核对顺序查询该资源的官方 ROS Schema 或 `GetResourceType` 元数据，不得凭字段名或 API/SDK 参数推断字段、取值或 ROS 层级。按通用规则仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值。

可引用返回属性（用于 `Fn::GetAtt` 或 `Outputs`，只能指向**已声明的本类型资源**）：`BackupJobId`（本次备份任务 ID）、`DBClusterId`（所属集群 ID）。官方资源页仅列出这两个返回属性，不要为该资源臆造其他输出；`BackupJobId` 标识本次备份任务，不是集群 ID，两者按用途区分后选择，不要混用；需要备份集等其他标识时先查官方 Schema 确认。集群 ID 来自输入参数时，也可按通用规则用 `Ref` 引用对应已声明参数输出，不得对参数或伪参数写 `Fn::GetAtt`。

适用条件与依赖排序：仅在用户明确要求为集群创建备份时声明本资源，新建集群、数据库、账号等常规编排不默认追加。集群 ID 经参数传递时不会形成对同栈 `DBCluster` 资源的隐式依赖，同栈创建时用 `Fn::GetAtt` 属性引用或 `DependsOn` 显式排序。用户明确要求按环境条件启用备份资源或输出时，按[开通 PolarDB for AI](knowledge://clouds/aliyun/products/polardb/ai-task.md)专题的 ROS 通用 `Conditions` 写法处理，条件名、比较取值与操作数顺序逐字按用户指定，仅在明确要求时添加。目标集群状态与引擎是否允许发起备份、备份任务的执行进度与结果、备份集生成及备份期间对集群的影响由部署方在云端核对，本页仅覆盖模板生成与离线校验。

最短片段（对既有集群发起备份；占位符，逻辑 ID 与参数名以用户指定为准）：不声明集群资源，已有集群 ID 由调用方以 String 参数传入，不设 `Default`；`Properties` 显式写出，仅含必填属性 `DBClusterId` 并用 `Ref` 引用该已声明参数：

```json
"<用户指定的备份资源逻辑ID>": {
  "Type": "ALIYUN::POLARDB::Backup",
  "Properties": {
    "DBClusterId": { "Ref": "<集群ID参数名>" }
  }
}
```

- 本例仅声明一个 `ALIYUN::POLARDB::Backup` 资源，不创建集群，适用于“集群已存在，对其发起一次备份并输出备份任务 ID”的场景；仅补充用户要求、必填或条件必填的属性，不添加未要求的资源、属性、输出、`Conditions` 或参数元数据，所有参数由调用方提供。
- 输出用 `{ "Fn::GetAtt": ["<备份资源逻辑ID>", "BackupJobId"] }` 取已声明资源的 `BackupJobId` 返回属性；需要输出所属集群 ID 本身时，可改取本资源的 `DBClusterId` 返回属性，或用 `Ref` 引用已声明的集群 ID 参数，以用户要求为准；不得对参数或伪参数写 `Fn::GetAtt`，也不要为该资源臆造其他输出。
- 经参数传入集群 ID 不会形成对同栈 `DBCluster` 的隐式依赖；同栈新建集群时，仅把 `DBClusterId` 的取值改为对集群资源 `DBClusterId` 属性的 `Fn::GetAtt`（集群逻辑 ID 以用户指定为准），其余写法不变。

## 官方来源

- Backup：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-backup>（中文官方页，本页字段与输出的依据）
