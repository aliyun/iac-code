# 视频点播 VOD

本页覆盖阿里云视频点播 VOD 在 ROS 模板中的存储管理能力：资源 `ALIYUN::VOD::Storage` 与数据源 `DATASOURCE::VOD::Storage` 的用途、属性约束、返回值与典型用法。字段、必填性与返回值已按官方文档及 ROS GetResourceType 属性摘要离线核对（见文末「官方来源」）；摘要未覆盖的取值与语义，以目标官方 schema 和文档页为准。适用条件：编写或修改 `ROSTemplateFormatVersion` 为 `2015-09-01` 的 ROS 模板并做离线校验（validate）；本页仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。本页读取地址为 `knowledge://clouds/aliyun/products/vod/vod.md`。

## 导航

- [产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：资源引用、`DependsOn`、条件部署、常用函数
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：`AssociationProperty` 等参数元数据

## 能力与资源关系

- `ALIYUN::VOD::Storage` 将已有 OSS 自有 Bucket 添加到视频点播，必填 `StorageLocation` 与 `StorageType`。Bucket 须为 VOD 支持地域中的标准存储。
- `DATASOURCE::VOD::Storage`：按 `StorageLocation` 查询单个已存在存储的信息，只读，不创建或修改存储；查询结果（如 `GroupId`）可用于 `Outputs` 或其他资源的属性引用。
- 依赖约束：数据源查询依赖目标存储已存在。查询同栈新建的存储时，应通过 `Ref` / `Fn::GetAtt` 引用该存储资源形成隐式依赖；若属性值不含引用，则须显式 `DependsOn` 该存储资源，确保创建完成后再查询。查询外部已有存储时，由调用方保证存储已在云端存在并提供正确的存储标识，否则部署阶段查询失败（离线 validate 无法发现该问题）。

## 资源属性：ALIYUN::VOD::Storage

属性均位于 `Resources.<逻辑ID>.Properties` 下，为一层标量字段：

| 属性 | 类型 | 必填 | 说明与约束 |
|---|---|---|---|
| `StorageLocation` | string | 必填 | 存储地址，使用点播存储管理中识别的地址格式。 |
| `StorageType` | string | 必填 | 存储类型。离线摘要未附带已核实的枚举约束，取值以官方文档 / GetResourceType schema 为准；需要具体取值时先查询（见「未核实字段的查询与重试」），不得臆造。 |
| `DefaultUpload` | boolean | 可选 | 是否默认上传。仅在用户要求或条件必填时写入，取值为布尔 `true` / `false`，不是字符串。 |

## 数据源属性：DATASOURCE::VOD::Storage

属性均位于 `Resources.<逻辑ID>.Properties` 下：

| 属性 | 类型 | 必填 | 说明与约束 |
|---|---|---|---|
| `StorageLocation` | string | 必填 | 待查询存储的标识（官方摘要表述为 "The ID of the Storage"），须指向已存在的 VOD 存储，不要误填 `GroupId` 等查询结果。同栈引用新建存储时，可用 `Fn::GetAtt` 取其 `StorageLocation` 返回属性作为查询值。 |
| `RefreshOptions` | string | 可选 | 栈更新时数据源的刷新策略。`AllowedValues`：`Always`、`Never`；`Never` 表示栈更新时不刷新数据源。`Always` 在每次栈更新时刷新，默认值为 `Never`。 |

- 数据源没有 `StorageType`、`DefaultUpload` 属性，两类资源的属性集不可混用。
- 同名字段 `StorageLocation` 的语义差异：资源侧为存储地址（输入），数据源侧为待查询存储的标识；资源返回的 `StorageLocation` 可作为数据源的查询输入。

## 返回值（Fn::GetAtt 可用属性）

`ALIYUN::VOD::Storage` 与 `DATASOURCE::VOD::Storage` 的可用输出属性相同：

`CreateTime`、`DefaultUpload`、`GmtModified`、`GroupId`、`ResourceGroupId`、`StorageAcl`、`StorageLocation`、`StorageUsage`、`Type`

- `Fn::GetAtt` 只能取上述列表中的属性，且必须分别指向对应的已声明资源逻辑 ID，不得混用存储资源与数据源。
- 输出属性的类型与具体语义未在离线摘要中给出，以官方文档为准，需要时查询官方 schema，未核实的语义不要推断。

## 典型场景：添加自有 Bucket 并查询存储

在同一模板中创建 `ALIYUN::VOD::Storage`，由 `DATASOURCE::VOD::Storage` 通过 `Fn::GetAtt` 引用新建资源的 `StorageLocation` 返回属性：既传入存储标识，也建立隐式依赖，保证查询发生在创建完成之后，无需额外 `DependsOn`。下例使用中性占位名称，仅写必填属性、不主动补可选默认值；实际生成时须逐字替换为用户指定的名称；`StorageType` 的实际取值须经官方 schema 确认后由调用方提供：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "StorageLocationValue": { "Type": "String" },
    "StorageTypeValue": { "Type": "String" }
  },
  "Resources": {
    "VodStorage": {
      "Type": "ALIYUN::VOD::Storage",
      "Properties": {
        "StorageLocation": { "Ref": "StorageLocationValue" },
        "StorageType": { "Ref": "StorageTypeValue" }
      }
    },
    "VodStorageInfo": {
      "Type": "DATASOURCE::VOD::Storage",
      "Properties": {
        "StorageLocation": { "Fn::GetAtt": ["VodStorage", "StorageLocation"] }
      }
    }
  },
  "Outputs": {
    "StorageGroupId": {
      "Label": "存储分组 ID",
      "Value": { "Fn::GetAtt": ["VodStorage", "GroupId"] }
    },
    "StorageUsageInfo": {
      "Label": "存储使用率",
      "Value": { "Fn::GetAtt": ["VodStorageInfo", "StorageUsage"] }
    }
  }
}
```

示例中的字段与引用均来自上文已核对的官方摘要，未添加可选属性（如 `DefaultUpload`、`RefreshOptions`）；模板为合法 JSON，可用于模板校验（validate）；数据源的真实查询结果只在部署阶段产生。校验是否通过以实际执行的校验步骤为准，不得宣称未执行的校验已通过。

输出元数据约定：`Label`、`Description` 位于 `Outputs.<输出名>` 下，属于输出元数据，不是资源属性，也不构成新增资源或输出；共享页[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)的 Outputs 约定要求输出定义 `Label`，上例为最短结构示意未展示。题面明确限定输出内容时以题面为准。

## 条件约束与易错点

- 资源与输出定义均支持 `Condition` 字段，引用 `Conditions` 中已声明的条件名，可按参数取值选择性创建资源/输出；条件常用 `Fn::Equals` 构造，两个操作数可为 `{"Ref": "<参数名>"}` 与字面量。仅在用户明确要求时引入条件，不主动添加。
- `RefreshOptions` 仅接受 `Always` / `Never`；`DefaultUpload` 是 boolean，写成字符串会导致校验失败。
- `StorageType` 枚举未在离线摘要中核实，不要把任何示例取值固化为事实。
- 数据源查询失败（如存储不存在）发生在部署阶段，离线 validate 通过不代表云端查询成功。

## 通用编写约束

- 用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代；用户指定的命名及未授权改动的部分必须原样保留。本页示例中的名称仅为结构占位。
- `Ref` 的合法目标：已声明资源、已声明参数、支持的 ROS 伪参数（如 `ALIYUN::StackId`）。
- `Fn::GetAtt` 的合法目标：仅限已声明资源的合法返回属性；不能把参数或伪参数作为被取属性的资源。两条规则适用目标不同，须分别核对，不得合并为同一组合法目标。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（如 `DefaultUpload`、`RefreshOptions`）可以介绍，但只在用户需要或满足启用条件时写入。
- `AssociationProperty`、`AssociationPropertyMetadata` 等参数元数据位于 `Parameters` 下对应参数的定义内（完整路径 `Parameters.<参数名>.AssociationProperty`），仅按用户明确指定的字段和值填写。
- 任务必需但未确认的字段（如 `StorageType` 的具体取值）应查询目标官方 schema（ROS GetResourceType / 官方资源文档）；仍无法确认时在交付说明中如实写明，不得填入猜测值。
- 本页的资源约束只适用于上述 VOD 资源类型；修改既有模板时不得据此删除或改写其他非目标资源。

## 未核实字段的查询与重试

1. 先读本页与「导航」中的共享 Wiki，确认资源关系与已核实字段。
2. 字段或取值未确认 → `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})` 获取官方 schema；部分环境中 API 元数据工具名为 `aliyun_api_doc`（同样传 `product`、`action`），以当前环境实际暴露的工具为准。
3. 不熟悉的资源类型或属性 → `aliyun_doc_search`（ROS 传 `category_id=28850`）；摘要不够 → `web_fetch` 获取完整官方文档。
4. 瞬时失败（API 元数据暂不可用、DNS 解析失败等）：短暂等待后原样重试同一调用一次；仍失败则如实报告临时故障，不得把 API 当作不支持，也不得凭记忆补写未核实取值；改用本页已核实字段，并标注未确认项需查官方 schema。

## 必要校验与交付边界

1. 模板写入后回读并做 JSON 解析，确认结构完整。
2. 逐项核对 `Ref` / `Fn::GetAtt` 表达式与用户指定的逻辑 ID、参数名、属性名一致；输出名与取值表达式按题面保留。
3. 核对必填属性齐全、属性类型与枚举合法、仅声明用户要求的资源与输出。
4. 云端校验（网络可用时）：`aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": <模板文件路径>})`；`TemplateURL` 支持当前工作目录内的本地文件路径，工具会自动读取文件内容。云端校验不可用时，完成上述离线检查并如实说明。
5. 校验通过仅证明模板结构与 schema 合法；模板生成与离线校验不代表库存、权限、部署或运行时健康已验证，不得作此类宣称。

## 官方来源

- `ALIYUN::VOD::Storage`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-vod-storage
- `DATASOURCE::VOD::Storage`：https://help.aliyun.com/zh/ros/developer-reference/datasource-vod-storage

以上链接记录离线官方摘要的出处，不需要联网抓取。字段与输出按具体资源分别核对；遇到版本差异或本页未覆盖的字段时，应重新查询上述官方文档或 ROS GetResourceType schema。
- [视频点播存储管理与自有 Bucket 的前置条件](https://help.aliyun.com/zh/vod/user-guide/manage-vod-storage-media/)
