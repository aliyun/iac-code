# 智能体沙箱（Sandbox）ROS 参考

本页地址：`knowledge://clouds/aliyun/products/sandbox/sandbox.md`。覆盖阿里云智能体沙箱的 ROS 资源 `ALIYUN::Sandbox::Sandbox` 与数据源 `DATASOURCE::Sandbox::SandboxConnection`，适用于编写与离线校验“创建智能体沙箱并查询其连接信息”的 ROS 模板。属性名、必填性与取值约束已按离线官方 ROS 资源目录与 GetResourceType 属性摘要核对（见「官方来源」）；本页仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。摘要未覆盖或截断的字段、版本差异，使用前应查询目标资源类型的官方 schema 确认。

## 导航

- 产品知识索引：`knowledge://clouds/aliyun/products/index.md`
- ROS 模板最佳实践（条件部署、函数、Outputs 规范）：`knowledge://clouds/aliyun/products/ros/ros-template.md`
- ROS 模板参数规范（AssociationProperty、Label、分组）：`knowledge://clouds/aliyun/products/ros/template-parameters.md`
- 本页章节：[资源关系与典型场景](#资源关系与典型场景)、[Sandbox 属性约束](#aliyunsandboxsandbox-属性约束)、[SandboxConnection 属性约束](#datasourcesandboxsandboxconnection-属性约束)、[模板编写通用规则](#模板编写通用规则)、[创建沙箱并查询连接地址](#创建沙箱并查询连接地址)、[离线校验与交付核对](#离线校验与交付核对)、[知识查询顺序与临时故障](#知识查询顺序与临时故障)、[官方来源](#官方来源)

## 资源关系与典型场景

典型场景：调用方经参数传入连接配置与供应方模板 → `ALIYUN::Sandbox::Sandbox` 创建沙箱实例 → `DATASOURCE::Sandbox::SandboxConnection` 按 `SandboxId` 查询该沙箱的连接信息 → `Outputs` 经 `Fn::GetAtt` 按需求输出沙箱标识或连接地址。

- `ALIYUN::Sandbox::Sandbox`：创建智能体沙箱实例。必填 `ConnectionConfig`、`Template`；返回属性 `SandboxId`。
- `DATASOURCE::Sandbox::SandboxConnection`：查询**已存在**沙箱的连接信息，不创建实例。必填 `ConnectionConfig`、`SandboxId`；返回属性 `AccessEndpoint`、`EnvdAccessToken`、`SandboxId`。
- 依赖方向：数据源必填属性 `SandboxId` 必须指向已存在的沙箱实例，来源有两种：
  1. 同模板创建的沙箱：`{"Fn::GetAtt": ["<沙箱逻辑ID>", "SandboxId"]}`，引用形成“先创建、后查询”的隐式依赖；隐式依赖无法表达的顺序用 `DependsOn` 声明。
  2. 外部已有实例：经参数传入（如 `Ref` 一个 String 参数），由调用方保证实例已存在；此时模板可只声明数据源而不创建沙箱资源，是否同模板创建由任务需求决定。
- 数据源的 `ConnectionConfig` 为必填，需显式提供，不会自动继承沙箱资源的连接配置（两者可引用同一参数）。
- 查询不会恢复（resume）沙箱，也不会延长其存活时间；沙箱到期（`Timeout`）独立于栈生命周期。
- 条件部署变体：需按参数取值选择创建或查询路径时，在 `Conditions` 中定义条件，并在相应资源与输出条目上声明 `Condition`（见通用规则）。
- `ConnectionConfig` 含 API 密钥。使用无默认值的 `Json` 参数承载并设置 `NoEcho: true`，由受信任的调用方传入。将 `EnvdAccessToken` 视为凭证，避免写入栈输出、模板字面量和日志。

## ALIYUN::Sandbox::Sandbox 属性约束

属性完整路径为 `Resources.<逻辑ID>.Properties.<属性名>`，属于资源配置对象；map 属性的内部键不在 `Properties` 层级展开，不得凭字段名或 API/SDK 参数推断 ROS 层级。

| 属性 | 类型 | 必填 | 约束与行为 |
| --- | --- | --- | --- |
| `ConnectionConfig` | map | 是 | E2B 连接配置。修改会替换资源。内部键见本节下方。 |
| `Template` | string | 是 | 供应方（provider）模板名称或 ID，不是 ROS 模板本身；AllowedPattern `\A[^\r\n]+\Z`，即非空单行字符串，不得含回车或换行。 |
| `EnvironmentVariables` | map | 否 | 创建时注入的环境变量；非字符串值会被 JSON 序列化。 |
| `Metadata` | map | 否 | 沙箱元数据。 |
| `Timeout` | integer | 否 | 沙箱存活秒数；Range Min 1、Max 86400。到期独立于栈生命周期；默认 300 秒，更新会自 API 调用时刻起重置剩余存活时间。 |

两个资源类型的 `Properties.ConnectionConfig` 都是 map：

| 子键 | 类型 | 必填 | 用途 |
| --- | --- | --- | --- |
| `api_key` | string | 是 | 由调用方提供的 E2B API 密钥 |
| `api_url` | string | 是 | 使用 HTTPS 的 E2B 控制面地址 |
| `domain` | string | 是 | 沙箱运行时地址使用的基础 DNS 域名 |
| `request_timeout` | number | 否 | 请求超时秒数，范围 1–300，默认 60 |
| `verify` | boolean | 否 | 验证 TLS 证书和主机名，默认 `true`，保持启用 |

`Fn::GetAtt` 可取 `SandboxId`。

## DATASOURCE::Sandbox::SandboxConnection 属性约束

属性完整路径为 `Resources.<逻辑ID>.Properties.<属性名>`。

| 属性 | 类型 | 必填 | 约束与行为 |
| --- | --- | --- | --- |
| `ConnectionConfig` | map | 是 | E2B 连接配置，内部键同上。修改会替换资源。 |
| `SandboxId` | string | 是 | 已存在沙箱的 ID；Length Min 1（非空）。查询不会恢复沙箱或延长其存活时间。 |
| `RefreshOptions` | string | 否 | 栈更新时数据源资源的刷新策略；`Always` 在每次栈更新时刷新，`Never` 在栈更新时不刷新。默认 `Never`。 |

返回属性包括 `AccessEndpoint`、`SandboxId` 和敏感属性 `EnvdAccessToken`。连接地址和沙箱 ID 可按需声明为 `Outputs`。

注意：`SandboxId` 既是该数据源的输入属性又是返回属性；`Properties` 中填写的是查询目标，`Fn::GetAtt` 取回的是查询结果，勿混淆两种用途。

## 模板编写通用规则

1. 保留用户命名：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代；用户指定的参数名、输出名、引用表达式及未授权改动的部分同样逐字保留。本页示例中的名称仅为占位符。
2. 最小属性补齐：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值。`EnvironmentVariables`、`Metadata`、`Timeout`、`RefreshOptions` 为可选能力，仅在用户要求或条件满足时写入，并满足各自约束。
3. 引用规则（两个运算符的合法目标不同，不得合并为同一组目标）：
   - `Ref`：可以引用已声明资源、已声明参数或支持的 ROS 伪参数（如 `ALIYUN::StackId`）。
   - `Fn::GetAtt`：只能获取已声明资源的合法属性（以上两节列出的返回属性）；不能把参数或伪参数作为被取属性的资源。
4. 模板格式版本：顶层格式版本键为 `ROSTemplateFormatVersion`，取值 `2015-09-01`；不得凭记忆改用未经官方文档核实的键名或版本值。
5. 显式声明：每个资源显式声明 `Properties` 对象；用户以文字指定的模式、版本或规格应落实到对应 ROS 属性，即使等于服务默认值也显式写入。
6. 类型匹配与参数：map 属性（如 `ConnectionConfig`）可经 `Json` 类型参数的 `Ref` 整体传入，string 属性经 `String` 参数传入；要求由调用方提供的参数不设置 `Default`。参数级属性只使用官方模板语法确认或用户明确指定的字段；`NoEcho`、`AssociationProperty`、`AssociationPropertyMetadata` 等位于 `Parameters` 下对应参数定义内，仅按用户明确指定的字段和值填写，不主动添加。
7. 条件分支：在 `Conditions` 中定义条件（如 `Fn::Equals` 比较参数引用与目标值），并在相应资源与输出条目上声明 `Condition`；引用的条件必须已定义。
8. Outputs：输出值可经 `Fn::GetAtt` 引用资源返回属性，只输出用户要求的属性；按通用 ROS 模板最佳实践（`ros-template.md`），所有输出变量必须定义 `Label`，应用访问链接类输出可用 `Console.` 前缀；用户明确指定的输出名称与 `Value` 表达式逐字保留。
9. 范围限定：本页资源类型约束仅适用于 `ALIYUN::Sandbox::Sandbox` 与 `DATASOURCE::Sandbox::SandboxConnection`；修改既有模板时不得据此删除其他既有非目标资源。
10. 未确认字段：任务必需但本页未覆盖、摘要截断或存在版本差异的字段，应通过 ROS `GetResourceType`（传入资源类型名）查询目标官方 schema；仍无法确认时明确说明，不得臆造参数值或部署能力描述。

## 创建沙箱并查询连接地址

占位符仅示意结构，实际逻辑 ID、参数名与输出名以用户指定为准并逐字保留。连接配置常由 `Type: Json` 参数承载，供应方模板常由 `Type: String` 参数承载，均由调用方提供，不预设默认值。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "ConnectionConfig": {
      "Type": "Json",
      "NoEcho": true
    },
    "ProviderTemplate": {
      "Type": "String"
    }
  },
  "Resources": {
    "Sandbox": {
      "Type": "ALIYUN::Sandbox::Sandbox",
      "Properties": {
        "ConnectionConfig": {
          "Ref": "ConnectionConfig"
        },
        "Template": {
          "Ref": "ProviderTemplate"
        }
      }
    },
    "SandboxConnection": {
      "Type": "DATASOURCE::Sandbox::SandboxConnection",
      "Properties": {
        "ConnectionConfig": {
          "Ref": "ConnectionConfig"
        },
        "SandboxId": {
          "Fn::GetAtt": [
            "Sandbox",
            "SandboxId"
          ]
        }
      }
    }
  },
  "Outputs": {
    "SandboxEndpoint": {
      "Label": "沙箱连接地址",
      "Value": {
        "Fn::GetAtt": [
          "SandboxConnection",
          "AccessEndpoint"
        ]
      }
    }
  }
}
```

- 查询外部已有沙箱时，数据源的 `SandboxId` 改为 `{"Ref": "<沙箱ID参数名>"}`；无需创建沙箱时可只声明数据源资源，输出相应只引用数据源的返回属性。
- `Outputs` 也可按需直接引用沙箱资源的返回属性，如 `{"Fn::GetAtt": ["<沙箱逻辑ID>", "SandboxId"]}`。
- 条件部署时，在 `Conditions` 定义条件，并为相应资源与输出条目加 `"Condition": "<条件名>"`。

## 离线校验与交付核对

交付前回读并核对（仅覆盖模板生成与离线校验）：

- 模板可被 JSON/YAML 解析；资源类型正确；仅包含用户要求的资源与输出。
- 必填属性齐全：两个类型均必填 `ConnectionConfig`，沙箱资源另必填 `Template`（非空单行），数据源另必填 `SandboxId`（非空）。
- 如使用可选属性：`Timeout` 在 1–86400 之间；`RefreshOptions` 仅限 `Always` / `Never`。
- `Ref` / `Fn::GetAtt` 目标均已声明且属性名在返回属性列表内；表达式与用户指定的逻辑 ID、参数名和引用目标逐项一致，未把参数或伪参数作为 `Fn::GetAtt` 的资源。
- 格式版本键为 `ROSTemplateFormatVersion`（`2015-09-01`）；`Condition` 引用已定义条件并按要求挂接到资源与输出；输出已按最佳实践定义 `Label`。
- 不宣称部署、库存、权限或运行时状态已验证。

## 知识查询顺序与临时故障

1. 先读本地知识库本页与任务随附的离线官方材料，再考虑在线检索。
2. 需要补充字段时使用文档搜索与 API 元数据工具（如 `aliyun_doc_search`、ROS `GetResourceType`）；离线环境下可能出现 DNS 解析失败（如 `Temporary failure in name resolution`）或 API 元数据暂不可用（`temporarily unavailable`）。此类属环境临时故障：按工具提示短暂等待后对同一调用最多重试一次；仍失败则如实报告临时故障，不得据此判定资源或 API 不受支持，也不要反复重试网络；应回退到本页已核对字段继续编写，并标注未确认部分。
3. 具体字段争议以官方资源定义（GetResourceType）核对为准，来源 URL 仅记录出处。

## 官方来源

- 字段依据为两个资源类型的 ROS `GetResourceType` schema。查询方式见 [GetResourceType](https://help.aliyun.com/zh/ros/api-getresourcetype)。
- 通用模板规则依据：`knowledge://clouds/aliyun/products/ros/ros-template.md`（条件部署、`DependsOn`、伪参数、Outputs `Label` 与 `Console.` 前缀）、`knowledge://clouds/aliyun/products/ros/template-parameters.md`（敏感参数 `NoEcho`、参数元数据位置、格式版本示例）。
