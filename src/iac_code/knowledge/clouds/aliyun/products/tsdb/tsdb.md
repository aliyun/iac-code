# 时序数据库 TSDB（ROS 资源参考）

本页地址：`knowledge://clouds/aliyun/products/tsdb/tsdb.md`。面向阿里云资源编排服务（ROS）原生模板的生成与离线校验，覆盖时序数据库 TSDB 的两类资源：`ALIYUN::TSDB::HiTSDBInstance`（实例创建）与 `ALIYUN::TSDB::InfluxDBUser`（InfluxDB 用户配置）。

## 适用范围与来源

- 本页仅覆盖上述两类资源；涉及其他 TSDB 资源时查询 ROS 官方资源目录与对应资源文档。不得把本页约束推广为产品全局限制，也不据此删除或限制模板中既有的其他非目标资源。
- 字段类型、必填性、枚举、范围与输出依据随附离线官方 ROS 资源目录及 `GetResourceType` 属性摘要逐项核对，各资源节末附官方来源 URL。
- 摘要未覆盖、被截断或描述异常的字段，任务必需时必须查询目标官方 schema（ROS `GetResourceType` 或官方文档）确认；无法确认时向调用方明确说明，不得凭字段名、记忆或 API/SDK 参数推断 ROS 层级与取值。
- 本页知识仅支撑模板生成与离线校验；规格库存、账号权限、部署结果与运行时健康未经验证，不得据此宣称云端可用。
- 文中示例均为占位符最短局部结构，仅示意语法；具体场景的取值选择不得推广为产品的全局限制。

## 导航

- [资源关系与典型编排](#资源关系与典型编排)
- [ALIYUN::TSDB::HiTSDBInstance](#aliyuntsdbhitsdbinstance)
- [ALIYUN::TSDB::InfluxDBUser](#aliyuntsdbinfluxdbuser)
- [通用模板规则](#通用模板规则)
- [独立模板示例](#独立模板示例)
- [查询顺序与重试](#查询顺序与重试)
- [未覆盖项与查询时机](#未覆盖项与查询时机)
- [交付前校验清单](#交付前校验清单)
- ROS 通用页：`knowledge://clouds/aliyun/products/ros/ros-template.md`（模板最佳实践：条件部署、DependsOn、常用函数）、`knowledge://clouds/aliyun/products/ros/template-parameters.md`（参数规范：AssociationProperty、Label、分组）

## 资源关系与典型编排

- `ALIYUN::TSDB::InfluxDBUser.Properties.InstanceId` 必须指向 TSDB for InfluxDB 实例。通过 String 参数传入已确认引擎的实例 ID。
- `ALIYUN::TSDB::HiTSDBInstance` 的 `EngineType` 是返回属性。当前资源 schema 未定义选择引擎的输入属性，勿直接把它返回的 `InstanceId` 用作 InfluxDB 用户的实例 ID。
- 实例网络字段须自洽：`VPCId`、`VSwitchId`、`ZoneId` 必填；`VSwitchId` 指定的交换机必须属于 `VPCId` 指定的 VPC。网络 ID 通常由调用方以参数传入，也可引用模板内声明的 `ALIYUN::ECS::VPC`、`ALIYUN::ECS::VSwitch` 资源。
- 条件化创建（参数 + `Fn::Equals` 等条件表达式）属于通用 ROS 语法：资源与其对应输出应声明同一 `Condition` 键，避免输出引用未创建的资源。

## ALIYUN::TSDB::HiTSDBInstance

创建 TSDB 实例。下列属性均位于该资源的 `Properties` 下。

### 必填属性

| 属性 | 类型 | 约束与说明 |
| --- | --- | --- |
| `InstanceClass` | string | 实例规格；摘要未给出规格枚举，且描述文本与 `InstanceStorage` 重复（疑似源文档串写），取值必须查官方 schema 确认，不得凭记忆填写 |
| `InstanceStorage` | integer | 存储容量，单位 GB；`Range: Min 40, Max 32000`（如 50 表示 50 GB） |
| `VPCId` | string | 实例连接的专有网络 VPC 的 ID |
| `VSwitchId` | string | 交换机 ID，必须属于 `VPCId` 指定的 VPC |
| `ZoneId` | string | 实例所在可用区 ID |

易错区分：`InstanceClass` 为规格（string），`InstanceStorage` 为容量（integer，40–32000 GB），勿因摘要描述错位而混淆两者。

### 可选属性与条件约束

| 属性 | 类型 | 启用条件与约束 |
| --- | --- | --- |
| `PayType` | string | 付费类型，`AllowedValues: ["POSTPAY", "PREPAY"]`（后付费/预付费），默认 `POSTPAY` |
| `Duration` | integer | 购买时长；仅 `PayType` 为 `PREPAY` 时有效；默认 1；`AllowedValues: [1, 2, 3, 4, 5, 6, 7, 8, 9]` |
| `PricingCycle` | string | 时长单位；仅 `PayType` 为 `PREPAY` 时有效；默认 `Month`；`AllowedValues: ["Month", "Year"]` |
| `InstanceAlias` | string | 实例别名 |
| `DiskCategory` | string | 摘要描述为 “The ID of the request.”（与字段不符）且未给枚举；语义与取值须查官方 schema 确认后再使用 |
| `SecurityIpList` | list | IP 白名单（完整路径 `Properties.SecurityIpList[]`），元素为单 IP 或 CIDR 网段字符串（官方示例：`127.0.0.1`、`192.168.0.1/24`） |

条件规则：`Duration` 与 `PricingCycle` 只在预付费（`PayType: PREPAY`）下生效；`PayType` 为 `POSTPAY` 或未设置时不要写入这两项（见最小填充规则）。

### 返回值（`Fn::GetAtt` 可用属性）

`ConnectionString`、`EngineType`、`InstanceId`、`OrderId`、`PublicConnectionString`、`ReverseVpcIp`、`ReverseVpcPort`。`EngineType` 取值枚举摘要未给出，不得据此断言实例引擎种类；未列出的属性名不得臆造。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-hitsdbinstance#concept-2021499

## ALIYUN::TSDB::InfluxDBUser

为 TSDB for InfluxDB 实例创建数据库用户。下列属性均位于该资源的 `Properties` 下。

### 必填属性

| 属性 | 类型 | 约束与说明 |
| --- | --- | --- |
| `InstanceId` | string | 目标 TSDB for InfluxDB 实例 ID，示例经参数 `Ref` 引用 |
| `Password` | string | 长度 8–32（`Length: Min 8, Max 32`）；须同时包含字母、数字和特殊字符，允许的特殊字符集为 `!@#$%^&*()_+-=` |
| `UserName` | string | 长度 1–16（`Length: Min 1, Max 16`）；可包含小写英文字母、数字、下划线 `_`，以小写英文字母开头，以小写英文字母或数字结尾 |
| `UserType` | string | `AllowedValues: ["normal", "admin"]`；`normal` 为普通用户，`admin` 为管理员 |

### 可选属性与条件约束

- `DatabasePermissions`（list，完整路径 `Properties.DatabasePermissions[]`）：用户可访问的数据库权限列表。**条件约束：`UserType` 为 `admin` 时不得指定该属性。** 每项为 map，必须提供 `Properties.DatabasePermissions[].DBName`（string，1–64 字符，命名规则同 `UserName`）和 `Properties.DatabasePermissions[].Permission`（string，`read` 表示读、`write` 表示写、`all` 表示读写）。

### 返回值（`Fn::GetAtt` 可用属性）

`InstanceId`、`UserName`、`UserType`。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3

## 通用模板规则

1. 逻辑 ID 逐字保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID；不得自行改名、添加后缀或用示例名称替代。参数名、输出名同样以用户指定为准；用户指定的命名及未授权改动的部分必须保留。
2. `Ref` 的合法目标：已声明资源、已声明参数或支持的 ROS 伪参数（以 ROS 官方文档列表为准）。
3. `Fn::GetAtt` 的合法目标：只能获取已声明资源的合法返回属性（属性名见各资源返回值列表）；不能把参数或伪参数作为被取属性的资源。第 2、3 条是两组不同的合法目标，分别适用，不得合并为同一组目标。
4. 最小填充：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；参数与输出的可选元数据（如 `Description`、`Label`）同样仅在用户明确要求时填写。本页仍介绍常用可选能力（如 `DatabasePermissions`、`SecurityIpList`、预付费周期）并说明启用条件，供按需选用。
5. 显式落实用户选择：用户以文字指定的资源模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入；用户指定的参数元数据逐项落实到 `Parameters` 下对应参数定义内。
6. 嵌套字段路径：常用嵌套字段须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。
7. 敏感值：`Password` 等敏感属性通过 String 参数传入时，设置 `"NoEcho": true`，并省略默认值。
8. 未确认字段：任务必需但本页未覆盖或描述不完整的字段，查询目标官方 schema；无法确认时明确说明，不得断言未经核实的参数取值、产品范围或云端部署结果。
9. 参数必填性的表达：ROS 原生模板以是否设置 `Default` 表达参数必填性——必填参数不设 `Default`（取值由调用方提供），有默认值的参数可省略输入，具体默认值仍需满足参数类型及调用条件。离线 ROS 参数规范（`knowledge://clouds/aliyun/products/ros/template-parameters.md`）未列出 `Required` 字段；任务要求“必填参数”时以无 `Default` 落实，不要向参数定义添加 `Required` 等官方 schema 未支持的键。参数字段合法性有疑问时查询 ROS 官方模板语法确认。

## 独立模板示例

场景 A 为既有 TSDB for InfluxDB 实例创建普通用户，仅授予指定数据库的读权限。用户名、密码、数据库名和实例 ID 由调用方提供。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "InfluxDBInstanceId": {
      "Type": "String"
    },
    "InfluxDBUserName": {
      "Type": "String",
      "MinLength": 1,
      "MaxLength": 16,
      "AllowedPattern": "^(?:[a-z]|[a-z][a-z0-9_]*[a-z0-9])$"
    },
    "InfluxDBPassword": {
      "Type": "String",
      "NoEcho": true,
      "MinLength": 8,
      "MaxLength": 32
    },
    "DatabaseName": {
      "Type": "String",
      "MinLength": 1,
      "MaxLength": 64,
      "AllowedPattern": "^(?:[a-z]|[a-z][a-z0-9_]*[a-z0-9])$"
    }
  },
  "Resources": {
    "InfluxDBUser": {
      "Type": "ALIYUN::TSDB::InfluxDBUser",
      "Properties": {
        "InstanceId": {
          "Ref": "InfluxDBInstanceId"
        },
        "UserName": {
          "Ref": "InfluxDBUserName"
        },
        "Password": {
          "Ref": "InfluxDBPassword"
        },
        "UserType": "normal",
        "DatabasePermissions": [
          {
            "DBName": {
              "Ref": "DatabaseName"
            },
            "Permission": "read"
          }
        ]
      }
    }
  },
  "Outputs": {
    "CreatedUserName": {
      "Label": "InfluxDB 用户名",
      "Value": {
        "Fn::GetAtt": [
          "InfluxDBUser",
          "UserName"
        ]
      }
    }
  }
}
```

场景 B 独立创建 TSDB 实例。规格由调用方提供，存储参数传入 40–32000 之间的整数。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "InstanceClass": {
      "Type": "String"
    },
    "InstanceStorage": {
      "Type": "Number",
      "MinValue": 40,
      "MaxValue": 32000
    },
    "VpcId": {
      "Type": "String"
    },
    "VSwitchId": {
      "Type": "String"
    },
    "ZoneId": {
      "Type": "String"
    }
  },
  "Resources": {
    "TsdbInstance": {
      "Type": "ALIYUN::TSDB::HiTSDBInstance",
      "Properties": {
        "InstanceClass": {
          "Ref": "InstanceClass"
        },
        "InstanceStorage": {
          "Ref": "InstanceStorage"
        },
        "VPCId": {
          "Ref": "VpcId"
        },
        "VSwitchId": {
          "Ref": "VSwitchId"
        },
        "ZoneId": {
          "Ref": "ZoneId"
        }
      }
    }
  },
  "Outputs": {
    "InstanceId": {
      "Label": "实例 ID",
      "Value": {
        "Fn::GetAtt": [
          "TsdbInstance",
          "InstanceId"
        ]
      }
    }
  }
}
```

## 查询顺序与重试

1. 先读本页与 ROS 通用页（见导航）；离线官方摘要已覆盖的字段直接采用，不必发起在线查询。
2. 字段未覆盖、描述截断或需精确 schema 时，调用 ROS `GetResourceType`，`ResourceType` 填完整类型名，如 `ALIYUN::TSDB::HiTSDBInstance`，也可查阅对应的官方资源文档。
3. `GetResourceType` 返回“元数据临时不可用”（API metadata temporarily unavailable）：短暂等待后原样重试同一调用一次；仍失败则如实报告临时故障，不得据此认定 API 不受支持或资源不存在，改用本页离线知识与官方文档 URL 继续，并标注未确认字段；避免无间隔连续重试。
4. `aliyun_doc_search` 出现名称解析失败（name resolution）等网络错误：视为网络不可用，转离线知识，不要反复重试搜索。
5. 涉及其他 TSDB 资源时查询官方资源目录与对应资源文档，不得把本页约束推广为产品全局限制。

## 未覆盖项与查询时机

以下字段/取值未在离线摘要中确认，任务需要时查询 ROS `GetResourceType` 或官方文档确认；无法确认则明确说明：`InstanceClass` 规格枚举、`DiskCategory` 语义与取值、`PayType` 默认值、`DatabasePermissions` 列表项结构、`UserName` 完整命名规则（含起始字符要求）、`HiTSDBInstance` 引擎取值与 `Ref` 返回值。

## 交付前校验清单

- 资源类型名逐字正确；`ROSTemplateFormatVersion` 为 `"2015-09-01"`；模板写入后回读并做解析校验（JSON 模板用 Python `json` 模块），逐项核对 `Parameters`/`Resources`/`Outputs` 键名与 `Ref`、`Fn::GetAtt` 表达式符合用户指定。
- 必填属性齐备且类型匹配；取值满足上表长度、枚举与范围约束（`Password`/`UserName` 长度与字符集、`UserType` 枚举、`InstanceStorage` 范围）；仅写入用户要求、必填或条件必填项，未主动添加可选默认值或未经要求的元数据。
- 条件规则：`UserType: admin` 未写 `DatabasePermissions`；`PayType` 非 `PREPAY` 未写 `Duration`、`PricingCycle`。
- 引用逐项核对：`Ref` 目标合法（已声明资源/已声明参数/支持的伪参数）；`Fn::GetAtt` 目标为已声明资源且属性在其返回值列表内，不能对参数或伪参数取属性；用户指定逻辑 ID 逐字保留。
- 参数元数据（如 `NoEcho`、`AssociationProperty`、`AssociationPropertyMetadata`）位于 `Parameters` 下对应参数定义内，按用户要求逐项核对。
- 参数必填性以无 `Default` 表达；参数定义未写入 `Required` 等官方 schema 未支持的键；`Type`、`AllowedValues` 等按用户指定逐项核对。
- 以上仅为离线结构与语法校验；库存、权限、部署可行性与运行时健康未验证，必要时向调用方说明官方 schema 查询结果与缺口。
