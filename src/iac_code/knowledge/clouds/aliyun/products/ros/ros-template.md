# ROS 模板最佳实践

## 常用资源

- ALIYUN::ECS::VPC: 创建专有网络
- ALIYUN::ECS::VSwitch: 创建交换机
- ALIYUN::ECS::SecurityGroup: 创建安全组（同时支持安全组规则）
- ALIYUN::ECS::InstanceGroup: 创建N个ECS实例（通过 `MaxAmount` 指定数量）
- 部署时随机生成密码或名称，用 `ALIYUN::RandomString`（`length`、`character_classes`），通过 `Fn::GetAtt: [资源名, value]` 引用随机密码或随机字符串。`GetResourceType` 可能拒绝该两段式类型，可用 ROS `ValidateTemplate` 验证。`AutoCompleteInput` 仅用于表单填值。

## 在实例中执行命令

云助手查询 Linux 进程时，[先取无表头快照再按关键字筛选](knowledge://common/linux-process-query.md)。

**不要使用 UserData + WaitCondition**。根据场景选择：

- **自定义命令** → `ALIYUN::ECS::RunCommand` + `CommandContent`
- **公共命令** → `ALIYUN::ECS::Invocation` + `CommandName`

私网实例安装软件前，核对[镜像、架构及软件源可达性](knowledge://clouds/aliyun/products/ecs/linux-package-installation.md)。

依赖执行结果时用 `Sync: true`，内层等待上限要小于命令的 `Timeout`，失败时非零退出。长任务轮询或 Web 健康检查见[ECS 初始化与服务验证](knowledge://clouds/aliyun/products/ros/ecs-initialization.md)。

### 命令示例

```yaml
# 自定义命令
RunSetup:
  Type: ALIYUN::ECS::RunCommand
  Properties:
    InstanceIds:
      - !Ref WebServer
    Type: RunShellScript
    Sync: true
    Timeout: 600
    ContentEncoding: PlainText
    CommandContent: |
      #!/bin/bash
      yum install -y nginx
      systemctl enable nginx
      systemctl start nginx

# 公共命令
InstallOpenClaw:
  Type: ALIYUN::ECS::Invocation
  Properties:
    InstanceIds:
      - !Ref WebServer
    CommandName: ACS-ECS-InstallOpenClaw-for-linux.sh
    Sync: true
    Timeout: 600
```

### 嵌套栈

```yaml
Resources:
  NetworkStack:
    Type: ALIYUN::ROS::Stack
    Properties:
      TemplateBody:
      Parameters:
        CidrBlock: 192.168.0.0/16
```

## 条件部署

对布尔表达式取反时，[Fn::Not](https://help.aliyun.com/zh/ros/user-guide/function-not) 直接接表达式。例如判断可选参数非空可写 `HasValue: {Fn::Not: {Fn::Equals: [!Ref OptionalId, '']}}`。把比较结果再包一层列表（如 `!Not [!Equals [!Ref OptionalId, '']]`）会导致两个输入分支都得到假。

也可先定义 `IsEmpty: !Equals [!Ref OptionalId, '']`，再写 `HasValue: {Fn::Not: IsEmpty}`。单元素条件名列表 `!Not [IsEmpty]` 也有效。对可选资源分别用空值和有效值核对 `Fn::If` 的实际结果，不能仅凭模板校验通过判断分支正确。

通过 Conditions 实现环境差异化：

```yaml
Conditions:
  IsProd: !Equals [!Ref Env, prod]
Resources:
  ProdBucket:
    Type: ALIYUN::OSS::Bucket
    Condition: IsProd
    Properties:
      BucketName: prod-bucket
```

`Fn::Equals` 不会把字符串转成布尔值。YAML 中，`Boolean` 开关用 `!Equals [!Ref Enabled, true]`（或 `false`），`String` 枚举用 `'true'` 或 `'false'`。验证时传入实际参数分别测试开和关，避免直接指定条件结果。

## 资源引用

- 通过 `!Ref` 和 `!GetAtt` 引用参数和资源属性，避免硬编码
- 使用 `DependsOn` 声明隐式依赖无法表达的顺序关系

## 常用函数

基础函数（Ref、Fn::GetAtt、Fn::Join、Fn::If、Fn::Equals 等）LLM 已熟悉，以下是容易用错的复杂函数。其他函数参考 aliyun_doc_search(keywords="ROS 函数", category_id=28850)。

### Fn::Sub

字符串变量替换。`${VarName}` 支持引用参数、伪参数（如 `${ALIYUN::StackId}`）、资源属性（如 `${Resource.Attr}`）。用 `${!VarName}` 保留字面量不替换。

```yaml
# 简写
!Sub "string-${VarName}"

# 带自定义变量映射
Fn::Sub:
  - "string-${Var1}-${Var2}"
  - Var1: value1
    Var2: value2
```

### Fn::Select

从列表按索引/切片，或从字典按 Key 选取。索引从 0 开始，支持负数。第三参数为默认值（可选）。

```yaml
# 按索引
!Select [index, list, defaultValue]

# 切片（start 默认 0，stop 默认 N，step 默认 1）
!Select ["start:stop:step", list]

# 按 Key
!Select [key, map, defaultValue]
```

### Fn::Replace

替换字符串中的子串，支持多个替换映射。

```yaml
Fn::Replace:
  - oldStr1: newStr1
    oldStr2: newStr2
  - originalString
```

### Fn::Jq

对 JSON 数据执行 jq 查询。

```yaml
Fn::Jq:
  - First/All
  - jqScript
  - jsonObject
```

- **First**：返回 jq 查询的第一个匹配值（字符串）
- **All**：返回 jq 查询的所有匹配值（列表）

jqScript 支持 jq 完整语法，包括管道 `|`、过滤 `select()`、变换 `{key: .field}` 等。

## Outputs

所有输出变量必须定义 Label。应用访问链接使用 `Console.` 前缀，会在 ROS 控制台概览页的「使用信息」中展示：

```yaml
Outputs:
  EcsPublicIp:
    Description: ECS 公网 IP
    Label: ECS Public IP
    Value: !GetAtt MyEcs.PublicIp
  Console.NginxUrl:
    Description: Nginx 访问地址
    Label: Nginx URL
    Value:
      !Sub
        - http://${Ip}
        - Ip: !Select [0, !GetAtt MyEcs.PublicIps]
```
