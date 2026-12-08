# 表格存储（Table Store / OTS）ROS 参考

适用范围：本页用于编写与离线校验阿里云表格存储的原生 ROS JSON 模板（`ROSTemplateFormatVersion: "2015-09-01"`），覆盖 `ALIYUN::OTS::Instance` 资源与 `DATASOURCE::OTS::Tables` 数据源，典型场景为“创建实例并通过数据源查询表列表”。本页地址为 `knowledge://clouds/aliyun/products/ots/ots.md`。字段约束依据离线官方资源文档与 GetResourceType 属性摘要逐项核对；本页只支撑模板生成与语法级校验，不构成库存、权限、部署或运行时健康已验证的结论。本页覆盖范围不是产品支持资源类型的全部，其他 OTS 资源需另行核对官方资源目录。未覆盖字段或版本差异，应先查询目标官方 schema（ROS/GetResourceType 或官方资源文档）再下结论。

## 导航

本页章节：

- 资源关系
- `ALIYUN::OTS::Instance` 字段与约束
- `DATASOURCE::OTS::Tables` 字段与输出
- 典型场景：创建实例并查询表列表
- 通用模板规则
- 查询顺序与重试
- 易错点与必要校验
- 官方来源

相关 Wiki（绝对 `knowledge://` 链接）：

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件部署（`Conditions` / `Fn::Equals`）、资源引用、常用函数与 Outputs 写法；按 iac-aliyun 技能要求，生成模板前必须先阅读。
- [产品导航](knowledge://clouds/aliyun/products/index.md)：产品归属不明或需查其他产品页时使用。

## 资源关系

- `ALIYUN::OTS::Instance` 创建表格存储实例，`InstanceName` 是其必填标识属性。
- `DATASOURCE::OTS::Tables` 按 `InstanceName` 查询指定实例下的表列表，属于只读数据源，不创建或修改实例与表；二者通过实例名关联。
- 数据源 `Properties.InstanceName` 的两种来源：
  - 查询已有实例：实例名由调用方提供，可 `Ref` 已声明的 String 参数。
  - 查询同栈创建的实例：使用 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceName"]}`，该属性在官方输出列表中；通过 `Fn::GetAtt` 引用同栈资源属性会形成 ROS 隐式依赖，数据源在实例创建后解析。
- `Ref` 对 `ALIYUN::OTS::Instance` 的返回值未在离线摘要中核实，不得假设其返回实例名；需要时应查询官方 schema 确认。
- 数据源输出取决于实例的真实内容，离线校验不验证运行时数据。

## ALIYUN::OTS::Instance 字段与约束

以下属性均写在该资源的 `Properties` 下：

| 属性路径 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Properties.InstanceName` | string | 是 | 实例名。`AllowedPattern`：`^[a-zA-Z][-a-zA-Z0-9]{1,14}[a-zA-Z0-9]$`，即总长 3–16，首字符为字母，末字符为字母或数字，中间允许字母、数字与连字符 `-`。 |
| `Properties.ClusterType` | string | 否 | 实例规格（集群类型），默认 `SSD`；`AllowedValues`：`SSD`、`HYBRID`。规格差异以官方文档为准。 |
| `Properties.Description` | string | 否 | 实例描述，最大长度 256（`Length.Max: 256`）。 |
| `Properties.Network` | string | 否 | 实例网络类型，默认 `NORMAL`；`AllowedValues`：`NORMAL`、`VPC`、`VPC_CONSOLE`。各网络类型的具体语义需要时核对官方文档。 |
| `Properties.Tags` | list | 否 | 实例标签，创建时最多 5 项（`Length.Max: 5`）；每个列表项为对象，含 `Key` 与 `Value`，其中 `Key` 必填、`Value` 可选。 |

嵌套路径说明：`Tags` 是 `Properties` 下的列表，完整路径为 `Properties.Tags[].Key` 与 `Properties.Tags[].Value`，不要与实例级属性混淆，也不得凭 API/SDK 参数名推断 ROS 属性层级。最短局部示例（占位符）：

```json
{
  "Properties": {
    "Tags": [
      {
        "Key": "Environment",
        "Value": "test"
      }
    ]
  }
}
```

可用输出属性（经 `Fn::GetAtt` 获取）：`InstanceName`、`PrivateEndpoint`、`PublicEndpoint`、`VpcEndpoint`。各端点输出在不同网络类型下的可用性以官方文档与实际返回为准。

条件规则与未确认字段：

- `ClusterType`、`Network` 为可选；用户未要求时不主动写入默认值 `SSD`/`NORMAL`；用户明确指定规格或网络模式时，即使等于默认值也要显式写入对应枚举值。
- 离线摘要未覆盖 `VPC`/`VPC_CONSOLE` 网络所需的附加绑定属性；需要时应查询官方 schema 确认，不得虚构属性名。

官方来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ots-instance#concept-266635

## DATASOURCE::OTS::Tables 字段与输出

以下属性均写在该数据源资源的 `Properties` 下：

| 属性路径 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Properties.InstanceName` | string | 是 | 表所属实例的名称；离线摘要未附加模式约束，但必须指向真实实例（已有实例或同栈创建的实例）。 |
| `Properties.RefreshOptions` | string | 否 | `Never`（默认）在栈更新时不刷新查询，`Always` 会重新查询。 |
| `Properties.TableName` | string | 否 | 查询指定表时提供表名。查询实例下的表列表时可省略。 |

可用输出属性（经 `Fn::GetAtt` 获取）：`TableNames`（表名列表）、`Tables`（表信息集合），二者是不同的输出属性。表详情列表中的 `TableName` 为字符串。

查询结果依赖云端实例与表的实际存在；离线语法校验不验证数据存在性。

官方来源：https://help.aliyun.com/zh/ros/developer-reference/datasource-ots-tables#concept-4800a6d

## 典型场景：创建实例并查询表列表

示例创建的是空实例。需要查询业务表时，请先创建表，再执行查询。

以下模板通过新实例的 `InstanceName` 查询其表列表。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "InstanceName": {
      "Type": "String"
    }
  },
  "Resources": {
    "TableStore": {
      "Type": "ALIYUN::OTS::Instance",
      "Properties": {
        "InstanceName": {
          "Ref": "InstanceName"
        }
      }
    },
    "TableQuery": {
      "Type": "DATASOURCE::OTS::Tables",
      "Properties": {
        "InstanceName": {
          "Fn::GetAtt": [
            "TableStore",
            "InstanceName"
          ]
        }
      }
    }
  },
  "Outputs": {
    "TableNames": {
      "Value": {
        "Fn::GetAtt": [
          "TableQuery",
          "TableNames"
        ]
      }
    }
  }
}
```

- 实例名由调用方参数提供，通过 `Ref` 引用已声明参数；所有参数值由调用方给出，不固化取值。
- 数据源通过 `Fn::GetAtt` 取同栈实例的 `InstanceName` 输出属性；输出通过 `Fn::GetAtt` 取数据源的 `TableNames` 属性。
- 示例仅证明结构与引用写法，不代表运行时查询结果；新建实例的表列表取决于实际运行状态。
- 需要按条件选择环境时：条件在 `Conditions` 中声明，常用 `{"Fn::Equals": [{"Ref": "<参数名>"}, "<枚举值>"]}` 比较参数引用与字面值；资源与输出通过 `"Condition": "<条件名>"` 绑定已声明的条件名。是否启用数据源、是否附加条件分支属于模板级选择，不构成产品全局限制。

## 通用模板规则

- 逻辑 ID 保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代；用户指定的命名及未授权改动的部分必须保留。
- 引用规则（两个运算符的合法目标集不同，不得合并，分别核对）：
  - `Ref` 可以引用已声明资源、已声明参数或支持的 ROS 伪参数。
  - `Fn::GetAtt` 只能获取已声明资源的合法属性，形如 `{"Fn::GetAtt": ["<资源逻辑ID>", "<属性名>"]}`，第一个元素必须是资源逻辑 ID；参数与伪参数不能作为被取属性的目标资源。
- 按需填写：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如 `ClusterType`、`Network` 的服务默认值）；用户以文字明确指定的资源模式、版本或规格必须落实到对应 ROS 属性，即使等于服务默认值也显式写入。常用可选能力（如 `Tags`、`RefreshOptions`）可以介绍，但须说明启用条件。参数默认值仅在用户要求时设置；`AllowedValues` 的内容与顺序按用户要求填写。
- 每个资源必须显式声明 `Properties`；`AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写。
- 资源范围：产品资源类型约束只适用于本次涉及的资源，不据此删除既有非目标资源；任务限定的资源范围不得推广为产品全局限制。
- 未确认字段：任务必需但本页未覆盖或版本存疑的字段，应查询目标官方 schema；无法确认时在交付中明确说明，不得臆造参数值或层级。

## 查询顺序与重试

1. 先查本页的资源关系与字段约束，并核对随任务提供的官方离线产品材料；生成模板前按 iac-aliyun 技能要求阅读 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
2. 本页未覆盖的字段、嵌套结构或版本差异，在环境提供云 API 工具时，用 `aliyun_api`（`product="ros"`、`action="GetResourceType"`）查询目标资源类型的官方 schema；不得凭字段名或 API/SDK 参数推断 ROS 属性层级。
3. 先确认工具可用性再谈重试：离线或受限运行环境可能不提供 `aliyun_api`、`aliyun_doc_search` 等云工具，以当前会话实际工具列表为准。工具不在列表时，不反复尝试调用，也不据此认定对应 API 不受支持；改用本页与随任务提供的离线官方资料完成核对，仍无法确认的字段在交付说明中如实标注未核实。
4. 工具可用但临时失败（超时、限流等）时，短暂等待后对同一调用重试一次；仍失败则如实报告临时故障，不得臆造字段。
5. 文档搜索（如 `aliyun_doc_search`）因网络/DNS 原因失败时，改用离线官方资料，不反复重试网络检索，并在交付说明中标注未能核实的字段。

## 易错点与必要校验

- `InstanceName` 不满足模式即非法：数字或连字符开头、连字符结尾、总长小于 3 或大于 16 均不通过 `AllowedPattern`。
- 枚举值区分大小写且须逐字使用：`SSD`/`HYBRID`、`NORMAL`/`VPC`/`VPC_CONSOLE`、`Always`/`Never`；`ClusterType` 与 `Network` 的枚举属于不同字段，不得混用。
- `Tags` 是列表（每项含 `Key`/`Value`），不是键值映射；超过 5 项或列表项缺少 `Key` 非法；`Description` 超过 256 字符非法。
- 输出属性名必须精确：实例的 `InstanceName`/`PrivateEndpoint`/`PublicEndpoint`/`VpcEndpoint` 与数据源的 `TableNames`/`Tables`，不得以近似字段名替代。
- 数据源 `InstanceName` 必填；查询同栈实例时使用已核实的 `Fn::GetAtt` 输出属性 `InstanceName`，不要假设 `Ref` 的返回值。
- 模板必须是合法 JSON，`ROSTemplateFormatVersion` 为 `"2015-09-01"`；写入后回读并执行 JSON 解析与 ROS 模板语法离线校验，逐项核对必填属性、枚举值、正则与长度限制、`Ref` / `Fn::GetAtt` 表达式、条件绑定与输出属性名符合用户要求。
- 环境提供 `aliyun_api` 时，可另用 `product="ros"`、`action="ValidateTemplate"` 做云端模板校验（`TemplateURL` 支持工作目录内本地文件路径）；校验失败则分析错误、修复后重试，按技能上限最多 5 轮。离线运行以本地 JSON 解析与语法核对为界，不宣称云端校验已执行。
- 本页知识仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 官方来源

字段约束依据 ROS 资源目录与 GetResourceType 属性摘要核对；URL 记录出处，不进行网络访问：

- `ALIYUN::OTS::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ots-instance#concept-266635
- `DATASOURCE::OTS::Tables`：https://help.aliyun.com/zh/ros/developer-reference/datasource-ots-tables#concept-4800a6d
