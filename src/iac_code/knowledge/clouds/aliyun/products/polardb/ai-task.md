# 开通 PolarDB for AI（AITask）

何时采用：用户明确要求为既有集群开通 PolarDB for AI 功能时阅读本页。该资源不创建集群、数据库或账号；目标集群与数据库账号须已存在或由同栈创建。


## ALIYUN::POLARDB::AITask（AI 任务）

在已有 PolarDB 集群上开通 PolarDB for AI 功能（创建 AI 任务）。该资源不创建集群，也不用于新建数据库或账号（账号创建与授权见[建库、账号与授权](knowledge://clouds/aliyun/products/polardb/database-account-privilege.md)）。最小场景是复用既有集群：不声明 `DBCluster`，已有集群 ID 由调用方以 String 参数传入 `DBClusterId`；同栈新建集群时改用 `Fn::GetAtt` 取 `DBCluster` 资源的 `DBClusterId`，由属性引用形成隐式依赖，集群资源逻辑 ID 以用户指定为准。

属性（依据官方 ROS 资源页，字段名逐字保留，来源见本页「官方来源」）：

- `DBClusterId`（String，必填）：所属集群的 ID。
- `Username`（String，必填）：用于开通 PolarDB for AI 功能的数据库账号，须已存在于目标集群，由调用方提供。
- `Password`（String，必填）：上述数据库账号的口令。按通用规则用 `NoEcho: true` 的 String 参数传入并遮蔽，不写明文，也不得出现在 `Outputs` 或描述中。
- `NodeType`（String，可选）：节点类型，允许值 `DLNode`（AI 节点，官方默认值）、`SearchNode`（搜索 AI 节点）。按通用规则不主动补齐该可选默认值；用户明确指定节点类型时，即使取值等于默认值 `DLNode` 也要显式写入，并优先通过参数引用而非写死取值。
- 其他部署模式的条件必填项本页未完整覆盖，使用前按[模板引用规则与离线校验](knowledge://clouds/aliyun/products/polardb/template-rules.md)的核对顺序查询该资源的官方 ROS Schema 或 `GetResourceType` 元数据确认，不得凭字段名或 API/SDK 参数推断字段或取值。

可引用返回属性：`DBClusterId`（所属集群 ID）。官方页仅列出该返回属性，不要为该资源臆造其他输出；需要输出账号名或节点类型等信息时，用 `Ref` 引用对应的已声明输入参数，不得对参数或伪参数写 `Fn::GetAtt`。

适用条件与依赖排序：目标集群与数据库账号必须先存在（由同栈资源创建，或既有资源经参数传入）。账号名、口令经参数传递时不会形成对同栈 `DBCluster`/`Account` 资源的隐式依赖，同栈创建时用属性引用或 `DependsOn` 显式排序；`Account` 没有可用于 `Fn::GetAtt` 的返回属性，账号名只能引用创建它时使用的同一参数或用户给定名称，与同栈 `Account` 的先后顺序须用 `DependsOn` 表达。目标地域与引擎版本对 PolarDB for AI 的支持、AI 节点规格售卖、账号能否开通该功能以及开通结果由部署方在云端核对，本页仅覆盖模板生成与离线校验。用户明确要求按环境条件启用资源或输出时，使用 ROS 通用 `Conditions` 机制（如 `Fn::Equals` 比较参数取值与给定值），并在资源与输出上声明对应 `Condition`；条件名、比较取值与操作数顺序逐字按用户指定，仅在明确要求时添加。

最短片段（复用既有集群开通 AI；占位符，逻辑 ID 与参数名以用户指定为准）：集群已存在，集群 ID 由调用方以 String 参数传入；只声明一个 `ALIYUN::POLARDB::AITask` 资源。四个参数均为 String、均无 `Default`、全部由调用方提供：集群 ID、节点类型（`DLNode` 或 `SearchNode`）、开通 AI 功能的数据库账号与口令（口令参数以 `NoEcho: true` 遮蔽回显）。`NodeType` 虽在 Schema 中可选，用户明确要求时仍经参数引用显式写入：

```json
"<用户指定的AI任务逻辑ID>": {
  "Type": "ALIYUN::POLARDB::AITask",
  "Properties": {
    "DBClusterId": { "Ref": "<集群ID参数名>" },
    "NodeType": { "Ref": "<节点类型参数名>" },
    "Password": { "Ref": "<口令参数名>" },
    "Username": { "Ref": "<账号名参数名>" }
  }
}
```

- `Properties` 逐项用 `Ref` 引用对应已声明参数，符合“`Ref` 可引用已声明参数”的通用规则；资源逻辑 ID 逐字保留用户指定值。
- 输出用 `{ "Fn::GetAtt": ["<AI任务逻辑ID>", "DBClusterId"] }` 获取已声明资源的合法返回属性；不得对参数或伪参数写 `Fn::GetAtt`。
- 同栈新建集群时，仅把 `DBClusterId` 的取值改为对集群资源 `DBClusterId` 属性的 `Fn::GetAtt`（集群逻辑 ID 以用户指定为准），其余写法不变。

## 官方来源

- AITask：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-aitask>（中文官方页，本页字段与输出的依据）
